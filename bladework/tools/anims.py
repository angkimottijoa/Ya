"""Original player animations for Bladework, written as key poses on the jointed rig (see rig.py).
Every pose is absolute (all limbs), feet are grounded automatically and two-handed grips are solved
numerically so the off hand actually reaches the hilt. `ANIMS` maps name -> dict(length, keys, loop, dist)."""
import math
import numpy as np
from rig import fk, point, ground, _rot

SHORT = dict(w="waist", ra="rightArm", rf="rightForearm", la="leftArm", lf="leftForearm", rl="rightLeg",
             rs="rightShin", ll="leftLeg", ls="leftShin", it="rightItem", root="root")
REST = {k: [0.0, 0.0, 0.0] for k in SHORT}
REST.update(rp=[0.0, 0.0, 0.0], hd=None, grip=False)

def P(base=None, **kw):
    p = {k: (list(v) if isinstance(v, list) else v) for k, v in (base or REST).items()}
    for k, v in kw.items():
        p[k] = [float(v), 0.0, 0.0] if isinstance(v, (int, float)) and k not in ("grip",) else (list(v) if isinstance(v, (list, tuple)) else v)
    return p

def to_rig(p, lift=True):
    q = {SHORT[k]: p[k] for k in SHORT}
    y = ground(q) if lift else 0.0
    q["root_pos"] = (p["rp"][0], y + p["rp"][1], p["rp"][2])
    return q

_last = {}
def solve_grip(p, key="g"):
    """Left arm pose that brings the left hand onto the hilt just below the right hand."""
    q = to_rig(p, lift=False); m = fk(q)
    hand = point(m, "rightItem", (-6, 15, 1)); tip = point(m, "rightItem", (-6, 15, -9))
    target = hand - (tip - hand) / 10.0 * 2.2
    def err(v):
        q["leftArm"] = [v[0], v[1], v[2]]; q["leftForearm"] = [v[3], 0, 0]
        return float(np.linalg.norm(point(fk(q), "leftForearm", (6, 13, 0)) - target))
    lo, hi = np.array([-130, -5, -28, -125.0]), np.array([25, 78, 12, 0.0])       # only what a real off arm can do
    rng = np.random.default_rng(7)
    best = np.array(_last.get(key, [-50, 40, 0, -60.0])); be = err(best)
    for v in rng.uniform(lo, hi, (60, 4)):
        e = err(v)
        if e + 2.0 < be: best, be = v, e        # prefer staying near the previous solution
    step = 20.0
    while step > 0.8:
        moved = False
        for i in range(4):
            for s in (step, -step):
                v = best.copy(); v[i] = np.clip(v[i] + s, lo[i], hi[i]); e = err(v)
                if e < be - 1e-3: best, be, moved = v, e, True
        if not moved: step /= 2
    _last[key] = best.tolist()
    return P(p, la=[round(x, 1) for x in best[:3]], lf=round(float(best[3]), 1))

BLADE_LEN = {"onehand": 22, "twohand": 18, "heavy": 22, "dagger": 8, "saber": 16, "ember": 8, "storm": 22, "frost": 22,     # (no spear: a shaft may cross the body)
             "sword": 22, "axe": 12, "longsword": 18, "greatsword": 22}
_NUDGE = np.random.default_rng(11).normal(0, 1, (260, 5))
def declip(p, length):
    """Smallest change to the sword arm / wrist that takes the blade out of the head, torso, off arm and legs."""
    from check_clip import hits, PARTS
    from rig import flip
    def clear(q):
        m = fk(to_rig(q, lift=False))
        a = (m["rightItem"] @ np.append(flip((-6, 15, -2.5)), 1))[:3]; b = (m["rightItem"] @ np.append(flip((-6, 15, 1 - length)), 1))[:3]
        return not any(hits(m, part, a, b, margin=-0.9) for part in PARTS if not (p.get("grip") and part.startswith("leftF")))
    if clear(p): return p
    for i, n in enumerate(_NUDGE):
        d = n * (6 + i * 0.22)
        q = P(p, ra=[p["ra"][0] + d[0], p["ra"][1], p["ra"][2] + abs(d[1])], rf=min(0.0, p["rf"][0] + d[2]),
              it=[p["it"][0] + d[3], p["it"][1] + d[4] * 0.5, p["it"][2]])
        if clear(q): return q
    return p

_current = [None]
def fin(p):
    length = BLADE_LEN.get((_current[0] or "").split(".")[0])
    if length and not any(abs(v) > 1 for v in p["root"]): p = declip(p, length)
    return solve_grip(p) if p.get("grip") else p

ANIMS = {}
def anim(name, keys, loop=False, dist=None):
    _current[0] = name
    keys = [(round(t, 3), fin(p)) for t, p in keys]
    ANIMS[name] = dict(length=keys[-1][0], keys=keys, loop=loop, dist=dist)

def sample(name, t):
    keys = ANIMS[name]["keys"]
    if t <= keys[0][0]: return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 1
            out = P(a)
            for k in list(SHORT) + ["rp"]:
                out[k] = [a[k][i] + (b[k][i] - a[k][i]) * f for i in range(3)]
            if a["hd"] is not None and b["hd"] is not None:
                out["hd"] = [a["hd"][i] + (b["hd"][i] - a["hd"][i]) * f for i in range(3)]
            out["grip"] = False
            return out
    return keys[-1][1]

# ------------------------------------------------------------------ building blocks
def legs(step=0.0, crouch=0.0, yaw=16):
    """Left foot leads. step 0..1 lengthens the stride, crouch 0..1 sinks the hips."""
    return dict(ll=[-20 - 26 * step - 14 * crouch, -6, -3], ls=24 + 22 * step + 34 * crouch,
                rl=[16 + 16 * step - 8 * crouch, yaw, 5], rs=10 + 6 * step + 40 * crouch)
def torso(yaw, lean=6):
    return dict(w=[lean, yaw, 0])
HS = lambda x, tilt=0: [x, 0, 90 - tilt]           # right arm in a horizontal slashing plane

STANCE = {
    "onehand": P(ra=[-30, 0, 30], rf=-62, it=[22, 0, 0], la=[-30, 0, -14], lf=-78, **torso(24), **legs()),
    "twohand": P(ra=[-38, -22, 10], rf=-58, it=[12, 0, 0], grip=True, **torso(20), **legs(0.1)),
    "heavy":   P(ra=[-24, 0, 34], rf=-124, it=[-6, 0, 0], la=[-12, 0, -10], lf=-30, **torso(26, 4), **legs(0.15)),
    "spear":   P(ra=[14, 0, 14], rf=-34, it=[20, 0, 0], grip=True, **torso(30, 8), **legs(0.25, 0.1)),
    "dagger":  P(ra=[-34, 0, 20], rf=-70, it=[24, 0, 0], la=[-40, 0, -22], lf=-95, **torso(18, 14), **legs(0.1, 0.3)),
    "saber":   P(ra=[-12, -38, 8], rf=-62, it=[70, 0, 0], la=[-8, 0, -10], lf=-48, **torso(-26, 10), **legs(0.3, 0.2)),
    "fist":    P(ra=[-48, 0, 14], rf=-112, la=[-58, 0, -10], lf=-102, **torso(22, 8), **legs(0.05, 0.1)),
}
GUARD = {
    "onehand": P(ra=[-72, 0, 72], rf=-14, la=[-62, 26, 0], lf=-58, **torso(8, 12), **legs(0.2, 0.55)),
    "twohand": P(ra=[-80, 0, 66], rf=-12, it=[0, 0, 0], grip=False, la=[-92, 34, 0], lf=-30, **torso(6, 12), **legs(0.25, 0.5)),
    "heavy":   P(ra=[-66, 0, 80], rf=-10, it=[-25, 0, 0], la=[-84, 30, 0], lf=-40, **torso(10, 16), **legs(0.3, 0.6)),
    "spear":   P(ra=[-92, 0, 84], rf=-20, it=[0, 0, 0], la=[-96, 44, 0], lf=-24, **torso(4, 12), **legs(0.3, 0.5)),
    "dagger":  P(ra=[-80, 0, 62], rf=-40, it=[0, 0, 0], la=[-70, 30, 0], lf=-80, **torso(10, 16), **legs(0.1, 0.6)),
    "saber":   P(ra=[-84, 0, 58], rf=-12, la=[-80, 30, 0], lf=-46, **torso(4, 10), **legs(0.25, 0.5)),
    "fist":    P(ra=[-72, -18, 0], rf=-124, la=[-72, 18, 0], lf=-124, **torso(0, 14), **legs(0.1, 0.5)),
}
RUN_ARM = {
    "onehand": dict(ra=[38, 0, 16], rf=-34, it=[-18, 0, 0]),
    "twohand": dict(ra=[30, 0, 14], rf=-40, it=[-25, 0, 0]),
    "heavy":   dict(ra=[42, 0, 18], rf=-18, it=[-40, 0, 0]),
    "spear":   dict(ra=[30, 0, 18], rf=-48, it=[26, 0, 0]),
    "dagger":  dict(ra=[30, 0, 22], rf=-70, it=[-10, 0, 0]),
    "saber":   dict(ra=[-6, -40, 8], rf=-66, it=[72, 0, 0]),
    "fist":    dict(ra=[-30, 0, 12], rf=-100),
}
STYLES = list(STANCE)

def living(style):
    S = STANCE[style]
    # idle: slow breathing around the stance
    def breathe(a):
        return P(S, w=[S["w"][0] + a, S["w"][1], 0], ra=[S["ra"][0] - a * 1.5, S["ra"][1], S["ra"][2] + a * 0.6],
                 rf=S["rf"][0] - a * 1.2, la=[S["la"][0] - a, S["la"][1], S["la"][2]])
    anim(f"{style}.idle", [(0, breathe(0)), (0.7, breathe(1.6)), (1.35, breathe(0.4)), (2.0, breathe(-1.4)), (2.7, breathe(0))], loop=True)
    # walk / run cycles, driven by distance travelled
    def cycle(name, hip, knee, lean, sway, arms, n=8):
        keys = []
        for i in range(n + 1):
            ph = 2 * math.pi * i / n
            def leg(p):  # hip swing plus a knee lift while the leg travels forward
                return [-hip * math.sin(p)], knee * max(0.0, math.cos(p)) ** 1.5 + 8
            (lh,), lk = leg(ph); (rh,), rk = leg(ph + math.pi)
            pose = P(S, w=[S["w"][0] * 0.6 + lean, S["w"][1] * (0.5 if lean > 10 else 1) + sway * math.sin(ph), 0],
                     ll=[lh, -4, -2], ls=lk, rl=[rh, 6, 2], rs=rk, **arms)
            if "la" not in arms and not S["grip"]:
                pose = P(pose, la=[S["la"][0] + hip * 0.45 * math.sin(ph + math.pi), S["la"][1], S["la"][2]])
            keys.append((i / n, pose))
        anim(name, keys, loop=True, dist=True)
    cycle(f"{style}.walk", 26, 42, 2, 5, {})
    run = dict(RUN_ARM[style]); run["grip"] = False
    if style != "fist": run.update(la=None)
    cycle_arms = {k: v for k, v in run.items() if v is not None}
    def run_cycle():
        keys = []
        for i in range(9):
            ph = 2 * math.pi * i / 8
            hip, knee = 46, 78
            lh, lk = -hip * math.sin(ph), knee * max(0.0, math.cos(ph)) ** 1.3 + 12
            rh, rk = -hip * math.sin(ph + math.pi), knee * max(0.0, math.cos(ph + math.pi)) ** 1.3 + 12
            arms = dict(cycle_arms)
            arms["la"] = [-10 + 40 * math.sin(ph + math.pi), 0, -10]; arms["lf"] = -70
            if style == "fist": arms["ra"] = [-10 + 40 * math.sin(ph), 0, 10]; arms["rf"] = -70
            keys.append((i / 8, P(S, w=[18, 6 * math.sin(ph), 0], ll=[lh, -3, -2], ls=lk, rl=[rh, 3, 2], rs=rk, **arms)))
        anim(f"{style}.run", keys, loop=True, dist=True)
    run_cycle()
    G = GUARD[style]
    anim(f"{style}.guard", [(0, G), (0.8, P(G, w=[G["w"][0] + 1.5, G["w"][1], 0])), (1.6, G)], loop=True)
    recoil = P(G, w=[G["w"][0] - 14, G["w"][1] + 6, 0], ra=[G["ra"][0] + 16, G["ra"][1], G["ra"][2] - 8], rp=[0, 0, 1.5])
    anim(f"{style}.guard_hit", [(0, G), (0.06, recoil), (0.3, G)])
    # parry: the weapon snaps outward, opening the attacker up
    anim(f"{style}.parry", [(0, G), (0.07, P(G, ra=HS(-60, 20), rf=-20, **torso(-18, 6))),
                            (0.16, P(G, ra=HS(10, 30), rf=-10, **torso(34, 2), **legs(0.5, 0.2))),
                            (0.32, P(G, ra=HS(16, 30), rf=-12, **torso(36, 2), **legs(0.5, 0.2))), (0.5, S)])
    # reactions
    flinch = P(S, w=[-16, S["w"][1] - 10, 0], ra=[S["ra"][0] + 20, 0, 30], la=[-10, 0, -30], grip=False, **legs(-0.2, 0.15))
    anim(f"{style}.hit", [(0, S), (0.06, flinch), (0.3, S)])
    reel = P(S, w=[-26, 8, 0], ra=[-30, 0, 62], rf=-25, la=[-30, 0, -62], lf=-25, grip=False, hd=[-14, 0, 0], ll=[14, 0, -4], ls=20, rl=[-24, 10, 4], rs=30)
    anim(f"{style}.stagger", [(0, S), (0.12, reel), (0.55, P(reel, w=[-18, 4, 0], rp=[0, 0, 1])), (0.9, S)])
    # dazed: thrown back on its heels, chest open, arms hanging wide, head lolling - and swaying
    reel0 = P(S, w=[-34, 4, 0], ra=[20, 0, 46], rf=-20, la=[20, 0, -46], lf=-20, grip=False, hd=[-22, 0, 0], ll=[22, 0, -6], ls=26, rl=[-30, 10, 6], rs=44, rp=[0, 0, 2.5])
    reel1 = P(S, w=[-22, -8, 5], ra=[10, 0, 34], rf=-28, la=[14, 0, -38], lf=-24, grip=False, hd=[-12, 10, 0], ll=[14, 0, -6], ls=30, rl=[-22, 10, 6], rs=40, rp=[0, 0, 1.5])
    reel2 = P(S, w=[-26, 8, -5], ra=[14, 0, 38], rf=-24, la=[10, 0, -34], lf=-28, grip=False, hd=[-16, -10, 0], ll=[16, 0, -6], ls=28, rl=[-24, 10, 6], rs=42, rp=[0, 0, 1.5])
    anim(f"{style}.stun", [(0, S), (0.12, reel0), (0.6, reel1), (1.3, reel2), (2.0, reel1), (2.7, reel2), (3.4, reel1), (4.0, reel2)])
    # dodges
    tuck = dict(w=[52, 0, 0], ra=[-70, 0, 10], rf=-110, la=[-70, 0, -10], lf=-110, ll=[-112, 0, 0], ls=122, rl=[-104, 0, 0], rs=122, grip=False, hd=[30, 0, 0])
    keys = [(0, S), (0.06, P(S, w=[40, 0, 0], grip=False, **legs(0.4, 0.8)))]
    for i in range(1, 9):
        a = 45 * i
        R = _rot(a, 0, 0); c = np.array([0, 10.0, 0]); pos = np.array([0, 5.0, 0]) - R @ c   # spin about the hips
        keys.append((0.06 + 0.42 * i / 8, ("raw", P(S, root=[a, 0, 0], rp=[0, float(pos[1]), float(pos[2])], **tuck))))
    keys += [(0.56, ("raw", P(S, root=[360, 0, 0], w=[30, 0, 0], grip=False, **legs(0.3, 0.7)))), (0.68, ("raw", P(S, root=[360, 0, 0])))]
    ANIMS[f"{style}.roll"] = dict(length=0.68, keys=[(t, p[1] if isinstance(p, tuple) else p) for t, p in keys], loop=False, dist=None,
                                  raw={round(t, 3) for t, p in keys if isinstance(p, tuple)})
    back = P(S, w=[-16, S["w"][1], 0], ll=[30, 0, -4], ls=18, rl=[-38, 12, 4], rs=48, rp=[0, 2, 0])
    anim(f"{style}.backstep", [(0, S), (0.07, back), (0.22, P(back, rp=[0, 0.5, 0])), (0.4, S)])
    for side, sgn in (("left", -1), ("right", 1)):
        lean = P(S, root=[0, 0, 14 * sgn], w=[10, S["w"][1], -8 * sgn], rp=[0, 1.5, 0],
                 ll=[-10, 0, -26 if sgn < 0 else 10], ls=30, rl=[-10, 12, 26 if sgn > 0 else -10], rs=30)
        anim(f"{style}.step_{side}", [(0, S), (0.07, lean), (0.22, P(lean, rp=[0, 0.3, 0])), (0.4, S)])

for s in STYLES: living(s)

# ------------------------------------------------------------------ attacks
def chain(prev, dur_ticks, S):
    if not prev: return S
    p = sample(prev, dur_ticks / 20)
    if abs(p["root"][1]) % 360 < 1 or abs(p["root"][1]) % 360 > 359: p = P(p, root=[p["root"][0], 0, p["root"][2]])   # a finished spin is a fresh start
    return p

def cut_r2l(name, S, ti, end, start=None, tilt=8, power=1.0, two=False, low=0.0):
    """Horizontal cut from the right shoulder across to the left hip. ti = impact time."""
    g = dict(grip=two)
    if two: g.update(it=[0, 0, 0])
    w = ti * 0.5
    anim(name, [(0, start or S),
        (w, P(S, ra=HS(28, tilt), rf=-78, **torso(46 * power, -2), **legs(0.0, low), **g)),
        (ti, P(S, ra=HS(-92, tilt * 0.5), rf=-8, **torso(-12 * power, 10), **legs(0.6 * power, low + 0.1), **g)),
        (ti + 0.07, P(S, ra=HS(-128, 24), rf=-16, **torso(-48 * power, 12), **legs(0.75 * power, low + 0.15), **g)),
        (ti + 0.07 + (end - ti) * 0.35, P(S, ra=HS(-132, 26), rf=-20, **torso(-50 * power, 12), **legs(0.7 * power, low + 0.15), **g)),
        (end, S)])

def cut_l2r(name, S, ti, end, start=None, tilt=8, power=1.0, two=False, low=0.0):
    """Backhand cut returning from the left hip out to the right."""
    g = dict(grip=two, it=[0, 180, 0])
    w = ti * 0.45
    anim(name, [(0, start or S),
        (w, P(S, ra=HS(-130, tilt + 22), rf=-22, **torso(-52 * power, 8), **legs(0.3, low), **g)),
        (ti, P(S, ra=HS(-78, tilt * 0.5), rf=-6, **torso(14 * power, 8), **legs(0.6 * power, low + 0.1), **g)),
        (ti + 0.07, P(S, ra=HS(-8, 0), rf=-30, **torso(48 * power, 4), **legs(0.7 * power, low + 0.1), **g)),
        (ti + 0.07 + (end - ti) * 0.35, P(S, ra=HS(2, 0), rf=-36, **torso(50 * power, 4), **legs(0.65 * power, low + 0.1), **g)),
        (end, S)])

def chop(name, S, ti, end, start=None, power=1.0, two=False, air=False, hop=0.0):
    """Overhead cut ending low in front."""
    g = dict(grip=two, it=[0, 0, 0])
    lg0 = dict(ll=[-70, 0, 0], ls=95, rl=[-30, 8, 0], rs=85) if air else legs(-0.1, 0.0)
    lg1 = dict(ll=[-40, 0, 0], ls=30, rl=[20, 8, 0], rs=50) if air else legs(0.9 * power, 0.35)
    anim(name, [(0, start or S),
        (ti * 0.6, P(S, ra=[-205, 0, 10], rf=-72, **torso(14, -16 * power), rp=[0, hop, 0], **lg0, **g)),
        (ti, P(S, ra=[-62, 0, 2], rf=-10, **torso(-6, 24 * power), rp=[0, hop * 0.3, 0], **lg1, **g)),
        (ti + 0.06, P(S, ra=[-22, 0, 2], rf=-6, **torso(-10, 34 * power), **lg1, **g)),
        (ti + 0.06 + (end - ti) * 0.4, P(S, ra=[-18, 0, 2], rf=-8, **torso(-10, 34 * power), **lg1, **g)),
        (end, S)])

def thrust(name, S, ti, end, start=None, power=1.0, two=False, high=0):
    """A thrust from the ground up: the weight goes back and the blade is levelled at the foe over the off hand; the hips go, the arm still behind them; the shoulder;
    and last the arm, all of it in one line from the back foot to the point, turning in the hand as it goes home. It stays there. Then the elbow draws it back, and the feet follow."""
    g = dict(grip=two); k = min(1.15, power); yaw = 44 if two else 58
    coil = P(S, ra=[40 - high * 0.5, 0, 20], rf=-112, it=[70 + high, 0, 0], la=[-76, 14, 0], lf=-14, **torso(yaw * k, -3), **legs(0.10, 1.0), rp=[0, 0, 3.0 * k], **g)
    held = P(coil, ra=[46 - high * 0.5, 0, 22], rf=-116, w=[-5, yaw * k + 5, 0], rp=[0, 0, 3.8 * k])
    hips = P(S, ra=[4 - high * 0.7, 0, 14], rf=-92, it=[84 + high, 0, 8], la=[-44, 10, -8], lf=-34, **torso(14, 12), **legs(0.75 * k, 0.55), rp=[0, 0, -2.6 * k], **g)
    home = P(S, ra=[-93 - high, 0, 0], rf=-6, it=[82 + high, 0, 34], la=[44, 0, -24], lf=-26, **torso(-46 * k, 24), **legs(1.5 * k, 0.60), rp=[0, 0, -7.0 * k], **g)
    past = P(home, ra=[-99 - high, 0, -2], rf=-1, it=[82 + high, 0, 48], la=[54, 0, -28], lf=-16, **torso(-52 * k, 27), **legs(1.62 * k, 0.70), rp=[0, 0, -8.4 * k], **g)
    rest = P(home, ra=[-94 - high, 0, 0], rf=-5, it=[82 + high, 0, 42], la=[46, 0, -24], lf=-24, **torso(-47 * k, 25), rp=[0, 0, -7.6 * k], **g)
    draw = P(S, ra=[-34 - high * 0.4, 0, 10], rf=-74, it=[84 + high * 0.6, 0, 10], la=[-8, 0, -18], lf=-46, **torso(-6, 14), **legs(0.8 * k, 0.40), rp=[0, 0, -4.2 * k], **g)
    r = end - ti
    anim(name, [(0, start or S), (ti * 0.42, coil), (ti * 0.60, held), (ti * 0.80, hips), (ti, home), (ti + min(0.05, r * 0.14), past), (ti + r * 0.42, rest), (ti + r * 0.70, draw), (end, S)])

def rising(name, S, ti, end, start=None, power=1.0, two=False):
    """Upward cut from low on the left to high on the right."""
    g = dict(grip=two, it=[0, 180, 0])
    anim(name, [(0, start or S),
        (ti * 0.55, P(S, ra=HS(-150, 55), rf=-40, **torso(-40 * power, 26), **legs(0.5, 0.5), **g)),
        (ti, P(S, ra=HS(-80, 20), rf=-10, **torso(10, 6), **legs(0.7, 0.2), **g)),
        (ti + 0.08, P(S, ra=HS(-20, -40), rf=-24, **torso(40 * power, -10), **legs(0.5, 0.0), **g)),
        (ti + 0.08 + (end - ti) * 0.35, P(S, ra=HS(-14, -46), rf=-30, **torso(42 * power, -10), **legs(0.5, 0.0), **g)),
        (end, S)])

def whirl(S, t0, t1, turns, two=False, low=0.2):
    """Key poses for whole-body spins (root yaw) with the blade held out."""
    g = dict(grip=two, it=[0, 0, 0]); keys = []
    n = 4 * turns
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        keys.append((t, P(S, root=[0, -90 * i, 0], ra=HS(-70 - 12 * (i % 2), 4), rf=-12, hd=[0, 0, 0],
                          **torso(-20, 10), **legs(0.5 if i % 2 else 0.2, low), **g)))
    return keys
def turned(p, turns):
    return P(p, root=[0, -360 * turns, 0])

# ------------------------------------------------------------------ mobs
def mob_moves():
    Z = P(ra=[-78, 0, 0], la=[-78, 0, 0])                     # the usual arms-out shamble
    def swipe(name, arm, fore, sign):
        other = "la" if arm == "ra" else "ra"
        wind = P(Z, **{arm: [-150, 0, sign * 70], fore: -60, other: [-60, 0, -sign * 10]}, **torso(sign * 44, -8), **legs(0.0, 0.2))
        hit = P(Z, **{arm: [-95, 0, sign * 20], fore: -8, other: [-40, 0, -sign * 20]}, **torso(-sign * 30, 16), **legs(0.6, 0.25))
        thru = P(Z, **{arm: [-60, 0, -sign * 30], fore: -20, other: [-30, 0, -sign * 20]}, **torso(-sign * 48, 18), **legs(0.7, 0.25))
        anim(name, [(0, Z), (0.40, wind), (0.50, hit), (0.57, thru), (0.72, thru), (0.9, Z)])
    swipe("mob.swipe_r", "ra", "rf", 1)
    swipe("mob.swipe_l", "la", "lf", -1)
    up = P(Z, ra=[-200, 0, 10], rf=-50, la=[-200, 0, -10], lf=-50, **torso(0, -18), **legs(-0.1, 0.1))
    down = P(Z, ra=[-45, 0, 4], rf=-6, la=[-45, 0, -4], lf=-6, **torso(0, 34), **legs(0.8, 0.5))
    anim("mob.slam", [(0, Z), (0.50, up), (0.62, P(up, **torso(0, -22))), (0.70, down), (0.95, down), (1.2, Z)])
    S = P(ra=[-24, 0, 12], rf=-30, la=[-10, 0, -8])            # weapon carried low at the side
    cut_r2l("mob.cut_r", S, 0.50, 1.0, tilt=14, power=1.1, low=0.15)
    cut_l2r("mob.cut_l", S, 0.50, 1.0, tilt=14, power=1.1, low=0.15)
    chop("mob.chop", S, 0.65, 1.2, power=1.2)
    thrust("mob.thrust", S, 0.45, 0.95, power=1.15)
    # the short preparation before every move: the weapon (or the claws) drawn back, the body coiled
    rdy = P(S, ra=[-58, 0, 34], rf=-78, la=[-24, 0, -16], lf=-30, **torso(30, 4), **legs(0.1, 0.35))
    anim("mob.ready", [(0, S), (0.16, rdy), (0.6, rdy)])
    rdu = P(Z, ra=[-40, 0, 26], rf=-70, la=[-40, 0, -26], lf=-70, **torso(0, 14), **legs(0.0, 0.4))
    anim("mob.ready_u", [(0, Z), (0.16, rdu), (0.6, rdu)])
    # the Blademaster fights from a real stance, with its whole body
    M = STANCE["onehand"]
    # its ultimate: feet planted, blade raised straight up while light gathers on it
    c0 = P(M, ra=[-60, 0, 20], rf=-90, la=[-40, 20, 0], lf=-80, **torso(10, 10), **legs(0.3, 0.6))
    c1 = P(M, ra=[-100, 0, 6], rf=-34, it=[40, 0, 0], la=[-66, 34, 0], lf=-96, **torso(0, -8), **legs(0.35, 0.45))
    anim("bm.charge", [(0, M), (0.25, c0), (0.55, c1), (0.9, P(c1, ra=[-104, 0, 9], **torso(3, -10))), (1.25, P(c1, ra=[-97, 0, 4], **torso(-3, -8))), (1.5, c1)])
    cut_r2l("bm.cut_r", M, 0.34, 0.72, tilt=14, power=1.25, low=0.3)
    cut_l2r("bm.cut_l", M, 0.30, 0.68, tilt=14, power=1.25, low=0.3)
    thrust("bm.rush", M, 0.40, 0.90, power=1.35)
    thrust("bm.counter", M, 0.14, 0.50, power=1.2)
    chop("bm.break", M, 0.80, 1.40, power=1.45, hop=5)
    k = [(0, M), (0.26, P(M, ra=HS(24, 4), rf=-70, **torso(48, 4), **legs(0.2, 0.5)))] + whirl(M, 0.32, 0.74, 2, low=0.35)
    k += [(0.86, turned(P(M, ra=HS(-128, 22), rf=-18, **torso(-44, 12), **legs(0.7, 0.3)), 2)), (1.15, turned(M, 2))]
    anim("bm.spin", k)
    anim("bm.leap", [(0, M),
        (0.22, P(M, ra=[-50, 0, 10], rf=-80, **torso(0, 28), **legs(0.2, 0.95))),
        (0.40, P(M, ra=[-205, 0, 8], rf=-66, la=[-150, 0, -20], lf=-40, **torso(0, -20), ll=[-76, 0, 0], ls=102, rl=[-36, 8, 0], rs=94, rp=[0, 9, -3])),
        (0.55, P(M, ra=[-40, 0, 2], rf=-8, la=[20, 0, -30], lf=-50, **torso(-8, 44), **legs(1.0, 0.85), rp=[0, 0, -5])),
        (0.85, P(M, ra=[-36, 0, 2], rf=-10, la=[20, 0, -30], lf=-50, **torso(-8, 46), **legs(1.0, 0.85), rp=[0, 0, -5])), (1.15, M)])
    # the blow missed and the blade is buried in the ground: two heaves, then it is wrenched free
    sunk = P(S, ra=[-30, 0, 4], rf=-8, it=[40, 0, 0], la=[-34, 30, 0], lf=-20, **torso(-6, 46), **legs(0.9, 0.8))
    heave = P(sunk, ra=[-38, 0, 4], rf=-22, la=[-42, 30, 0], lf=-34, **torso(-6, 36), **legs(0.9, 0.7))
    free = P(S, ra=[-150, 0, 20], rf=-40, it=[0, 0, 0], la=[-20, 0, -30], lf=-40, **torso(20, -14), **legs(0.2, 0.1), rp=[0, 0, 2])
    anim("mob.stuck", [(0, S), (0.10, sunk), (0.40, sunk), (0.52, heave), (0.66, sunk), (0.85, heave), (1.0, sunk), (1.18, free), (1.32, free), (1.6, S)])
mob_moves()

def rival_moves():
    """The three knights' own (BP/scripts/rivals.js), beyond what every player can do."""
    S, H, D = STANCE["onehand"], STANCE["heavy"], STANCE["dagger"]
    rdy = P(S, ra=[-20, 0, 44], rf=-84, it=[10, 0, 0], la=[-54, 20, -6], lf=-50, **torso(42, 2), **legs(0.0, 0.45), rp=[0, 0, 1.5])
    anim("rival.ready", [(0, S), (0.16, rdy), (0.4, P(rdy, **torso(46, 1))), (0.8, rdy)])
    ris = P(S, ra=[-196, 0, 14], rf=-58, la=[-150, 26, 0], lf=-60, **torso(16, -14), **legs(0.0, 0.25), rp=[0, 0, 1.5])
    anim("rival.raise", [(0, S), (0.22, ris), (0.5, P(ris, ra=[-202, 0, 14], **torso(18, -17))), (0.9, ris)])
    # the blade before the face, and down to the side
    up = P(S, ra=[-74, -34, 0], rf=-96, it=[4, 0, 0], la=[-10, 0, -10], lf=-20, **torso(4, -2), **legs(-0.6, 0.0))
    anim("rival.salute", [(0, S), (0.35, up), (0.85, P(up, **torso(2, 4))), (1.05, P(S, ra=[-28, 0, 62], rf=-8, it=[0, 0, 0], la=[-10, 0, -10], lf=-20, **torso(14, 6), **legs(-0.4, 0.0))), (1.25, P(S, ra=[-28, 0, 66], rf=-6, **torso(16, 6), **legs(-0.4, 0.0))), (1.5, S)])
    # sunk low, all of it wound up behind him; and past you, the blade flung out where it went
    low = P(S, ra=[44, 0, 26], rf=-62, it=[34, 0, 0], la=[-74, 30, 0], lf=-34, **torso(64, 26), **legs(0.5, 1.0), rp=[0, -0.4, 2])
    anim("rival.low", [(0, S), (0.28, low), (0.7, P(low, **torso(68, 28), rp=[0, -0.6, 2.6])), (1.0, P(low, **torso(70, 28), rp=[0, -0.6, 2.8]))])
    cut = P(S, ra=HS(-96, 4), rf=-4, la=[46, 0, -40], lf=-20, **torso(-30, 26), **legs(1.3, 0.75), rp=[0, 0, -6])
    out = P(S, ra=HS(-140, 18), rf=-6, la=[40, 0, -50], lf=-20, **torso(-62, 22), **legs(1.4, 0.85), rp=[0, 0, -7])
    anim("rival.draw", [(0, P(low, **torso(70, 28))), (0.12, P(low, ra=HS(10, 0), rf=-40, **torso(30, 26), **legs(1.1, 0.6))), (0.2, cut), (0.28, out), (0.72, P(out, **torso(-64, 24))), (1.0, S)])
    # quite still: the blade level beside the helm, the other hand along it
    st = P(S, ra=[-92, 0, 58], rf=-98, it=[78, 0, 0], la=[-84, 40, 0], lf=-46, **torso(38, 6), **legs(0.45, 0.85))
    anim("rival.still", [(0, S), (0.2, st), (0.9, P(st, **torso(40, 8), **legs(0.45, 0.92))), (1.6, st)])
    fly = P(S, ra=[-200, 0, 12], rf=-50, la=[-176, 0, -14], lf=-40, **torso(0, -22), ll=[-70, 0, 0], ls=96, rl=[-22, 8, 0], rs=88)
    dive = P(S, ra=[-58, 0, 2], rf=-6, la=[30, 0, -30], lf=-30, **torso(-8, 46), **legs(1.0, 0.95))
    # (up in 0.6 s, a moment there, down in 0.2)
    anim("rival.leap", [(0, S), (0.12, P(S, ra=[20, 0, 20], rf=-70, **torso(20, 30), **legs(0.2, 1.0))), (0.4, fly), (1.25, P(fly, ra=[-212, 0, 12], **torso(0, -28))), (1.45, dive), (1.8, P(dive, **torso(-8, 48)))])
    g = dict(grip=True); fl2 = P(H, ra=[-196, 0, 14], rf=-44, it=[0, 0, 0], **torso(0, -24), ll=[-76, 0, 0], ls=100, rl=[-30, 8, 0], rs=90, **g); dv2 = P(H, ra=[-52, 0, 4], rf=-8, it=[0, 0, 0], **torso(-4, 48), **legs(1.0, 1.0), **g)
    anim("rival.fall", [(0, H), (0.12, P(H, ra=[10, 0, 24], rf=-80, **torso(24, 30), **legs(0.2, 1.0))), (0.36, fl2), (1.05, P(fl2, ra=[-206, 0, 14], **torso(0, -30))), (1.25, dv2), (1.65, P(dv2, **torso(-4, 50)))])
    # the greatsword driven into the ground, and got out again
    upq = P(H, ra=[-204, 0, 10], rf=-60, it=[0, 0, 0], **torso(12, -22), **legs(-0.1, 0.1), **g); dn = P(H, ra=[-46, 0, 2], rf=-4, it=[18, 0, 0], **torso(-8, 44), **legs(1.1, 0.8), **g); tug = P(dn, ra=[-54, 0, 2], rf=-18, **torso(-6, 34), **legs(1.0, 0.7), **g)
    anim("rival.quake", [(0, P(H, ra=[-150, 0, 20], rf=-80, **torso(20, -8), **legs(0, 0.2))), (0.30, upq), (0.50, dn), (0.95, P(dn, **torso(-8, 46))), (1.10, tug), (1.22, dn), (1.38, tug), (1.5, H)])
    # shoulder down
    br = P(H, ra=[10, 0, 30], rf=-70, it=[-20, 0, 0], la=[-66, 34, -8], lf=-104, **torso(-34, 34), **legs(0.4, 0.9))
    anim("rival.brace", [(0, H), (0.25, br), (0.45, P(br, **torso(-38, 38), rp=[0, 0, 2])), (0.7, br)])
    def stride(s): return P(br, **torso(-36 + 4 * s, 40), ll=[-20 - 44 * s, -4, 0], ls=46 - 24 * s, rl=[-20 + 44 * s, 6, 0], rs=46 + 24 * s, rp=[0, 0.6, 0])
    anim("rival.charge", [(0, stride(1))] + [(0.14 * i, stride(1 - 2 * (i % 2))) for i in range(1, 11)])
    sh = P(H, ra=[16, 0, 34], rf=-60, la=[-92, 12, -20], lf=-18, **torso(-46, 24), **legs(1.0, 0.4), rp=[0, 0, -5])
    anim("rival.shove", [(0, H), (0.12, P(H, ra=[0, 0, 34], rf=-90, la=[-50, 30, 0], lf=-120, **torso(30, 6), **legs(0, 0.5))), (0.25, sh), (0.42, P(sh, **torso(-50, 26))), (0.7, H)])
    wd = P(D, ra=[-20, 0, 100], rf=-14, la=[-20, 0, -100], lf=-14, **torso(0, -18), **legs(-0.5, 0.1), rp=[0, 1, 0])
    anim("rival.spread", [(0, D), (0.15, P(D, ra=[-70, 0, -30], rf=-90, la=[-70, 0, 30], lf=-90, **torso(0, 30), **legs(0.1, 0.9))), (0.35, wd), (0.6, P(wd, rp=[0, 1.4, 0])), (0.8, D)])
    # a flask out of the belt, to the visor, the head back; then thrown away
    dr = P(S, ra=[-12, 0, 24], rf=-30, la=[-112, 46, 0], lf=-112, **torso(-10, -10), **legs(-0.4, 0.0))
    anim("rival.drink", [(0, S), (0.18, P(S, la=[10, 0, -14], lf=-60, **torso(-14, 8), **legs(-0.3, 0.1))), (0.42, dr), (0.7, P(dr, la=[-120, 46, 0], **torso(-10, -16))), (0.95, P(dr, **torso(-10, -12))), (1.2, P(dr, la=[-120, 46, 0], **torso(-10, -18))), (1.36, P(S, la=[-60, 0, -70], lf=-10, **torso(-20, 4), **legs(0, 0.1))), (1.5, S)])
    # bent over the blade, breath after breath
    t0 = P(S, ra=[-44, 0, 6], rf=-14, it=[30, 0, 0], la=[-40, 26, 0], lf=-56, **torso(-4, 40), **legs(0.3, 0.7)); t1 = P(t0, ra=[-50, 0, 8], rf=-20, la=[-46, 26, 0], **torso(-2, 31), **legs(0.3, 0.6))
    anim("rival.tired", [(0, S), (0.15, t0)] + [(0.15 + 0.32 * i, t1 if i % 2 else t0) for i in range(1, 9)])
rival_moves()

def finishers(prefix, S, two=False):
    """Chest thrust on a stunned target, and the flurry of blows that follows, for one weapon class."""
    g = dict(grip=two)
    off0 = {} if two else dict(la=[-84, 34, 0], lf=-28)
    off1 = {} if two else dict(la=[44, 0, -34], lf=-46)
    # sink low and draw the weapon right back, hold the tension, then step through and drive it straight in with
    # the whole body; lean on it and twist; rip it out to the side
    load = P(S, ra=[48, 0, 28], rf=-116, it=[70, 0, 0], **off0, **torso(68, 4), **legs(-0.2, 0.75), rp=[0, 0, 2.5], **g)
    coil = P(load, ra=[50, 0, 29], rf=-118, **torso(70, 3), rp=[0, 0, 2.9])
    tense = P(load, ra=[54, 0, 30], rf=-120, **torso(72, 2), rp=[0, 0, 3.2])
    stab = P(S, ra=[-84, 0, -2], rf=-2, it=[86, 0, 0], **off1, **torso(-54, 30), **legs(1.0, 0.6), rp=[0, 0, -6], **g)
    deep = P(stab, ra=[-88, 0, -2], it=[86, 0, 34], **torso(-58, 34), rp=[0, 0, -7])
    rip = P(S, ra=HS(-18, 10), rf=-12, it=[10, 0, 0], **({} if two else dict(la=[-30, 0, -30], lf=-60)), **torso(38, 8), **legs(0.5, 0.3), rp=[0, 0, -2], **g)
    anim(f"{prefix}.exec", [(0, S), (0.40, load), (0.65, coil), (0.90, tense), (1.00, stab), (1.08, deep), (1.42, deep), (1.56, rip), (1.70, rip), (1.92, S)])
    # the flurry: short, violent blows with the whole body behind them
    cut_r2l(f"{prefix}.f1", S, 0.06, 0.24, tilt=34, power=1.35, low=0.35, two=two)
    cut_l2r(f"{prefix}.f2", S, 0.06, 0.24, tilt=34, power=1.35, low=0.35, two=two)
    chop(f"{prefix}.f3", S, 0.07, 0.25, power=1.3, two=two)
    cut_r2l(f"{prefix}.f4", S, 0.06, 0.24, tilt=-18, power=1.4, low=0.5, two=two)
    thrust(f"{prefix}.f5", S, 0.06, 0.24, power=1.25, two=two)

DUR = {}    # filled by build.py from moves.js: animation -> lock-out ticks
def build_attacks(DUR):
    c = lambda prev, S: chain(prev, DUR[prev], S)
    # ---- sword (one hand)
    S = STANCE["onehand"]
    cut_r2l("sword.c1", S, 0.20, 0.60)
    cut_l2r("sword.c2", S, 0.20, 0.60, start=c("sword.c1", S))
    k = [(0, c("sword.c2", S)), (0.08, P(S, ra=HS(24, 6), rf=-66, **torso(46, 4), **legs(0.2, 0.35)))] + whirl(S, 0.10, 0.38, 1)
    k += [(0.48, turned(P(S, ra=HS(-128, 22), rf=-18, **torso(-44, 12), **legs(0.7, 0.3)), 1)), (0.75, turned(S, 1))]
    anim("sword.c3", k)
    thrust("sword.c4", S, 0.20, 0.70, start=c("sword.c3", S), power=1.1)
    chop("sword.c5", S, 0.35, 1.0, start=c("sword.c4", S), power=1.25, hop=4)
    thrust("sword.dash", S, 0.25, 0.75)
    finishers("sword", S)
    chop("sword.air", S, 0.20, 0.70, air=True)
    k = [(0, S), (0.12, P(S, ra=HS(20, 4), rf=-70, **torso(44, 4), **legs(0.2, 0.3)))] + whirl(S, 0.16, 0.44, 1)
    k += [(0.58, turned(P(S, ra=[-205, 0, 10], rf=-72, **torso(14, -16), **legs(-0.1, 0)), 1)),
          (0.75, turned(P(S, ra=[-60, 0, 2], rf=-10, **torso(-6, 26), **legs(0.9, 0.4)), 1)),
          (0.81, turned(P(S, ra=[-20, 0, 2], rf=-6, **torso(-10, 36), **legs(0.9, 0.4)), 1)),
          (1.02, turned(P(S, ra=[-18, 0, 2], rf=-8, **torso(-10, 36), **legs(0.9, 0.4)), 1)), (1.3, turned(S, 1))]
    anim("sword.skill", k)
    # shield bash: the shield arm is driven straight forward behind the shoulder
    anim("shield.bash", [(0, S),
        (0.12, P(S, la=[30, 0, -30], lf=-110, **torso(-50, 4), **legs(0.0, 0.5))),
        (0.22, P(S, la=[-86, 10, 0], lf=-8, ra=[20, 0, 30], **torso(46, 22), **legs(1.0, 0.45), rp=[0, 0, -4])),
        (0.42, P(S, la=[-86, 10, 0], lf=-8, ra=[20, 0, 30], **torso(48, 24), **legs(1.0, 0.45), rp=[0, 0, -4])), (0.7, S)])
    # ---- axe / mace (one hand, heavy head)
    chop("axe.c1", S, 0.30, 0.85, power=1.15)
    cut_r2l("axe.c2", S, 0.35, 0.95, start=c("axe.c1", S), tilt=25, power=1.2, low=0.2)
    chop("axe.dash", S, 0.35, 0.95, power=1.3, hop=3)
    chop("axe.air", S, 0.25, 0.85, power=1.2, air=True)
    anim("axe.skill", [(0, S),
        (0.10, P(S, ra=[-40, 0, 10], rf=-60, **torso(10, 26), **legs(0.2, 0.9))),
        (0.34, P(S, ra=[-208, 0, 8], rf=-70, **torso(8, -20), ll=[-78, 0, 0], ls=100, rl=[-36, 8, 0], rs=92, rp=[0, 7, 0])),
        (0.58, P(S, ra=[-212, 0, 8], rf=-76, **torso(8, -24), ll=[-70, 0, 0], ls=96, rl=[-30, 8, 0], rs=88, rp=[0, 4, 0])),
        (0.65, P(S, ra=[-30, 0, 2], rf=-6, **torso(-8, 44), **legs(1.0, 0.75))),
        (1.05, P(S, ra=[-26, 0, 2], rf=-8, **torso(-8, 44), **legs(1.0, 0.75))), (1.4, S)])
    # ---- the White Tiger's Axe: raked like a paw (the claw marks themselves are tiger.js) - a rake from the upper
    #      right, one from the upper left, then a pounce into a great level rake; the dash is a rush of rakes, left
    #      and right, wound up overhead into the X
    cut_r2l("tiger.c1", S, 0.15, 0.6, tilt=50, power=1.1)
    cut_l2r("tiger.c2", S, 0.15, 0.6, start=c("tiger.c1", S), tilt=50, power=1.1)
    cut_r2l("tiger.c3", S, 0.40, 1.1, start=c("tiger.c2", S), tilt=4, power=1.45, low=0.35)
    # Heaven's Fall: it springs up with the axe drawn across it, hangs with it held out and back, in sight all the way, as
    # the tiger comes, then over and down with everything it has, and stays bent over the blow
    aw = P(S, ra=HS(-10, 10), rf=-36, la=[-40, 0, -40], lf=-40, **torso(38, 4), ll=[-70, 0, -4], ls=92, rl=[-30, 8, 4], rs=84); ah = P(S, ra=HS(-112, 38), rf=-24, la=[-66, 0, -58], lf=-16, **torso(-34, -6), ll=[-52, 0, -8], ls=70, rl=[12, 8, 8], rs=62)
    af = P(S, ra=[-34, 0, 4], rf=-8, la=[24, 0, -46], lf=-40, **torso(-10, 42), **legs(1.0, 0.85))
    anim("tiger.art", [(0, S), (0.08, P(S, ra=HS(-134, 20), rf=-30, **torso(-40, 20), **legs(0.3, 0.9))), (0.24, aw), (0.7, P(aw, **torso(32, 0))), (1.0, ah), (1.5, P(ah, **torso(-38, -8))), (1.66, P(ah, ra=[-176, 0, 14], rf=-50, **torso(10, -18))), (1.78, af), (2.25, P(af, **torso(-10, 44))), (2.6, S)])
    # the One Blow (tiger.js oneBlow): slowly, in the dark, the axe is brought up to the shoulder; it goes over the head as the Tiger's paw does; not a move; and down with the whole body behind it, as the paw comes down; and they stay bent over it
    bs = P(S, ra=HS(-118, 34), rf=-34, la=[-52, 0, -46], lf=-52, **torso(-30, 6), **legs(0.55, 0.5)); bh = P(S, ra=[-186, 0, 12], rf=-34, la=[-172, 0, -12], lf=-40, **torso(-6, -16), **legs(0.45, 0.35)); bd = P(S, ra=[-34, 0, 4], rf=-8, la=[24, 0, -46], lf=-40, **torso(-10, 44), **legs(1.0, 0.9))
    anim("tiger.fall", [(0, S), (0.12, P(S, **torso(10, 16), **legs(0.5, 0.6))), (0.8, bs), (1.95, P(bs, **torso(-34, 2))), (2.45, bh), (2.84, P(bh, ra=[-196, 0, 12], **torso(-6, -22))), (2.93, P(bh, ra=[-120, 0, 8], rf=-20, **torso(-8, 14))), (3.0, bd), (3.08, P(bd, **torso(-10, 50))), (3.95, P(bd, **torso(-10, 46))), (4.65, S)])
    rk_r = lambda pw: P(S, ra=HS(-128, 30), rf=-16, **torso(-44 * pw, 12), **legs(0.8, 0.25))
    rk_l = lambda pw: P(S, ra=HS(-6, 0), rf=-30, it=[0, 180, 0], **torso(44 * pw, 4), **legs(0.8, 0.25))
    anim("tiger.dash", [(0, S), (0.05, P(S, ra=HS(28, 40), rf=-78, **torso(40, -2), **legs(0.4, 0.2))),
        (0.12, rk_r(1)), (0.3, rk_l(1)), (0.5, rk_r(1)),
        (0.68, P(S, ra=[-205, 0, 10], rf=-72, **torso(14, -16), **legs(-0.1, 0.1))),
        (0.82, P(S, ra=HS(-110, 40), rf=-10, **torso(-30, 30), **legs(1.0, 0.45))),
        (0.98, P(S, ra=HS(-118, 40), rf=-12, **torso(-32, 32), **legs(1.0, 0.45))), (1.2, S)])
    chop("tiger.air", S, 0.20, 0.75, power=1.2, air=True)
    # ---- longsword (two hands)
    S = STANCE["twohand"]
    cut_r2l("longsword.c1", S, 0.20, 0.65, two=True, tilt=15)
    cut_l2r("longsword.c2", S, 0.20, 0.65, start=c("longsword.c1", S), two=True, tilt=15)
    thrust("longsword.c3", S, 0.25, 0.75, start=c("longsword.c2", S), two=True)
    chop("longsword.c4", S, 0.35, 0.95, start=c("longsword.c3", S), two=True, power=1.1)
    rising("longsword.dash", S, 0.25, 0.80, two=True)
    chop("longsword.air", S, 0.20, 0.72, two=True, air=True)
    anim("longsword.skill", [(0, S),
        (0.14, P(S, ra=HS(-150, 60), rf=-40, it=[0, 180, 0], grip=True, **torso(-42, 30), **legs(0.5, 0.7))),
        (0.25, P(S, ra=HS(-70, 10), rf=-8, it=[0, 180, 0], grip=True, **torso(16, 0), **legs(0.6, 0.1), rp=[0, 2, 0])),
        (0.33, P(S, ra=HS(-10, -50), rf=-20, it=[0, 180, 0], grip=True, **torso(40, -14), **legs(0.3, 0), rp=[0, 3, 0])),
        (0.55, P(S, ra=[-205, 0, 10], rf=-70, it=[0, 0, 0], grip=True, **torso(10, -18), **legs(0, 0), rp=[0, 1, 0])),
        (0.70, P(S, ra=[-58, 0, 2], rf=-10, it=[0, 0, 0], grip=True, **torso(-6, 28), **legs(0.9, 0.5))),
        (0.76, P(S, ra=[-20, 0, 2], rf=-6, it=[0, 0, 0], grip=True, **torso(-10, 36), **legs(0.9, 0.5))),
        (1.0, P(S, ra=[-18, 0, 2], rf=-8, it=[0, 0, 0], grip=True, **torso(-10, 36), **legs(0.9, 0.5))), (1.3, S)])
    # ---- greatsword (two hands, slow and wide)
    S = STANCE["heavy"]
    cut_r2l("greatsword.c1", S, 0.40, 1.15, two=True, tilt=12, power=1.25, low=0.25)
    chop("greatsword.c2", S, 0.50, 1.35, start=c("greatsword.c1", S), two=True, power=1.3)
    rising("greatsword.dash", S, 0.40, 1.2, two=True, power=1.2)
    chop("greatsword.air", S, 0.30, 1.1, two=True, power=1.3, air=True)
    finishers("greatsword", S, two=True)
    k = [(0, S), (0.2, P(S, ra=HS(24, 6), rf=-60, it=[0, 0, 0], grip=True, **torso(50, 4), **legs(0.2, 0.4)))] + whirl(S, 0.26, 0.80, 2, two=True, low=0.3)
    k += [(0.96, turned(P(S, ra=[-208, 0, 10], rf=-70, it=[0, 0, 0], grip=True, **torso(12, -20), **legs(-0.1, 0), rp=[0, 2, 0]), 2)),
          (1.10, turned(P(S, ra=[-56, 0, 2], rf=-8, it=[0, 0, 0], grip=True, **torso(-6, 30), **legs(1.0, 0.6)), 2)),
          (1.17, turned(P(S, ra=[-20, 0, 2], rf=-4, it=[0, 0, 0], grip=True, **torso(-10, 42), **legs(1.0, 0.7)), 2)),
          (1.50, turned(P(S, ra=[-18, 0, 2], rf=-6, it=[0, 0, 0], grip=True, **torso(-10, 42), **legs(1.0, 0.7)), 2)), (1.9, turned(S, 2))]
    anim("greatsword.skill", k)
    # ---- spear (two hands)
    S = STANCE["spear"]
    thrust("spear.c1", S, 0.20, 0.62, two=True)
    thrust("spear.c2", S, 0.20, 0.62, start=c("spear.c1", S), two=True, high=14)
    # 3: the spear is swung right round, the whole body turning with it
    k = [(0, c("spear.c2", S)), (0.10, P(S, ra=HS(26, 4), rf=-60, it=[0, 0, 0], grip=True, **torso(48, 4), **legs(0.2, 0.35)))] + whirl(S, 0.14, 0.50, 1, two=True, low=0.3)
    k += [(0.60, turned(P(S, ra=HS(-128, 20), rf=-18, it=[0, 0, 0], grip=True, **torso(-44, 12), **legs(0.7, 0.3)), 1)), (0.88, turned(S, 1))]
    anim("spear.c3", k)
    # 4: charge in with a half-circle sweep, then turn that same motion straight into a thrust
    anim("spear.c4", [(0, c("spear.c3", S)),
        (0.10, P(S, ra=HS(30, 6), rf=-70, it=[0, 0, 0], grip=True, **torso(50, 0), **legs(0.1, 0.3))),
        (0.30, P(S, ra=HS(-92, 4), rf=-8, it=[0, 0, 0], grip=True, **torso(-14, 12), **legs(0.8, 0.3), rp=[0, 0, -2])),
        (0.38, P(S, ra=HS(-130, 22), rf=-18, it=[0, 0, 0], grip=True, **torso(-48, 14), **legs(0.9, 0.35), rp=[0, 0, -3])),
        (0.50, P(S, ra=[54, 0, 18], rf=-98, it=[44, 0, 0], grip=True, **torso(54, 4), **legs(0.3, 0.45), rp=[0, 0, -2])),      # drawn back out of the sweep
        (0.60, P(S, ra=[-78, 0, 0], rf=-6, it=[84, 0, 0], grip=True, **torso(-44, 26), **legs(1.0, 0.5), rp=[0, 0, -6])),     # and driven home
        (0.90, P(S, ra=[-80, 0, 0], rf=-4, it=[84, 0, 0], grip=True, **torso(-46, 28), **legs(1.0, 0.5), rp=[0, 0, -6])), (1.2, S)])
    thrust("spear.dash", S, 0.20, 0.80, two=True, power=1.2)
    chop("spear.air", S, 0.20, 0.72, two=True, air=True)
    finishers("spear", S, two=True)
    back = P(S, ra=[58, 0, 18], rf=-100, it=[44, 0, 0], grip=True, **torso(52, 4), **legs(-0.1, 0.3))
    out = P(S, ra=[-76, 0, 0], rf=-6, it=[82, 0, 0], grip=True, **torso(-40, 24), **legs(1.0, 0.45))
    anim("spear.skill", [(0, S), (0.14, back), (0.20, out), (0.42, out), (0.48, P(back, **torso(30, 8))), (0.55, P(out, ra=[-88, 0, 0], it=[92, 0, 0])),
                         (0.85, P(out, ra=[-88, 0, 0], it=[92, 0, 0])), (1.15, S)])
    # ---- dagger (fast; forward grip, switching to a reverse grip for the cuts)
    S = STANCE["dagger"]
    # 1: one quick cut, almost no recovery
    cut_r2l("dagger.c1", S, 0.10, 0.38, tilt=20, power=0.7, low=0.3)
    # 2: the grip is flipped and the blade ripped back across
    cut_l2r("dagger.c2", S, 0.14, 0.50, start=c("dagger.c1", S), tilt=6, power=1.15, low=0.35)
    # 3: a spin, the reversed blade cutting twice
    k = [(0, c("dagger.c2", S)), (0.05, P(S, ra=HS(-20, 10), rf=-50, it=[0, 180, 0], **torso(40, 6), **legs(0.2, 0.4)))]
    k += [(t, P(p, it=[0, 180, 0])) for t, p in whirl(S, 0.07, 0.32, 1, low=0.4)]
    k += [(0.42, turned(P(S, ra=HS(-120, 20), rf=-20, it=[0, 180, 0], **torso(-40, 12), **legs(0.6, 0.35)), 1)), (0.6, turned(S, 1))]
    anim("dagger.c3", k)
    # 4: a leap, and the dagger driven down with both the fall and the body behind it
    anim("dagger.c4", [(0, c("dagger.c3", S)),
        (0.10, P(S, ra=[-60, 0, 10], rf=-90, it=[0, 180, 0], **torso(0, 26), **legs(0.2, 0.9))),
        (0.24, P(S, ra=[-200, 0, 8], rf=-64, it=[0, 180, 0], la=[-150, 0, -20], lf=-40, **torso(0, -18), ll=[-74, 0, 0], ls=100, rl=[-34, 8, 0], rs=92, rp=[0, 7, -2])),
        (0.36, P(S, ra=[-42, 0, 2], rf=-10, it=[-30, 180, 0], la=[20, 0, -30], lf=-50, **torso(-8, 42), **legs(1.0, 0.8), rp=[0, 0, -4])),
        (0.60, P(S, ra=[-38, 0, 2], rf=-12, it=[-30, 180, 0], la=[20, 0, -30], lf=-50, **torso(-8, 44), **legs(1.0, 0.8), rp=[0, 0, -4])), (0.85, S)])
    cut_l2r("dagger.dash", S, 0.15, 0.60, tilt=10, power=1.1, low=0.5)
    finishers("dagger", S)
    chop("dagger.air", S, 0.15, 0.58, air=True)
    k = [(0, S)]
    for i in range(6):
        t = 0.05 + i * 0.1
        k += [(t, P(S, ra=[40, 0, 18], rf=-100, it=[40, 0, 0], **torso(30, 8), **legs(0.3, 0.3))),
              (t + 0.05, P(S, ra=[-70 - 10 * (i % 3), 6 * (i % 2) - 3, 0], rf=-8, it=[80, 0, 0], **torso(-26, 16), **legs(0.6, 0.3)))]
    k += [(0.70, P(S, ra=[58, 0, 18], rf=-104, it=[44, 0, 0], **torso(54, 4), **legs(0, 0.4))),
          (0.80, P(S, ra=[-78, 0, 0], rf=-4, it=[84, 0, 0], **torso(-42, 24), **legs(1.0, 0.4))),
          (0.98, P(S, ra=[-78, 0, 0], rf=-4, it=[84, 0, 0], **torso(-42, 24), **legs(1.0, 0.4))), (1.2, S)]
    anim("dagger.skill", k)
    # ---- saber (draw-cut style)
    S = STANCE["saber"]
    cut_l2r("saber.c1", S, 0.15, 0.52, tilt=-10, power=1.0, low=0.15)
    cut_r2l("saber.c2", S, 0.15, 0.52, start=c("saber.c1", S), tilt=14, power=1.0, low=0.15)
    cut_l2r("saber.c3", S, 0.25, 0.75, start=c("saber.c2", S), tilt=0, power=1.3, low=0.35)
    thrust("saber.thrust", S, 0.30, 0.85, start=c("saber.c3", S), power=1.25)
    cut_l2r("saber.dash", S, 0.20, 0.72, tilt=0, power=1.3, low=0.5)
    chop("saber.air", S, 0.20, 0.70, air=True)
    low = P(S, ra=[-6, -46, 8], rf=-70, it=[74, 0, 0], **torso(-44, 26), **legs(0.6, 0.8))
    cutp = P(S, ra=HS(-10, 0), rf=-14, it=[0, 180, 0], **torso(50, 16), **legs(1.0, 0.6))
    anim("saber.skill", [(0, S), (0.18, low), (0.25, cutp), (0.68, P(cutp, ra=HS(-4, 0))), (0.82, P(S, **torso(-10, 6))), (1.15, S)])
    # ---- bare hands
    S = STANCE["fist"]
    jab = lambda arm, fore, yaw: P(S, **{arm: [-86, 0, 0], fore: -6}, **torso(yaw, 10), **legs(0.4, 0.15))
    anim("fist.c1", [(0, S), (0.05, P(S, **torso(34, 8))), (0.10, jab("ra", "rf", -24)), (0.17, jab("ra", "rf", -26)), (0.34, S)])
    anim("fist.c2", [(0, c("fist.c1", S)), (0.05, P(S, **torso(-10, 8))), (0.10, jab("la", "lf", 40)), (0.17, jab("la", "lf", 42)), (0.34, S)])
    kick = P(S, w=[-18, 30, 0], rl=[-92, 0, 0], rs=8, ll=[6, -20, 0], ls=14, ra=[-30, 0, 40], la=[-50, 0, -30])
    anim("fist.c3", [(0, c("fist.c2", S)), (0.10, P(S, w=[4, 44, 0], rl=[-70, 0, 0], rs=110, ll=[4, -20, 0], ls=16)), (0.20, kick), (0.30, kick), (0.55, S)])
    fly = P(S, w=[-24, 20, 0], rl=[-88, 0, 0], rs=6, ll=[-30, 0, 0], ls=120, ra=[20, 0, 40], la=[20, 0, -40], rp=[0, 3, 0])
    anim("fist.dash", [(0, S), (0.10, P(S, w=[16, 20, 0], rl=[-60, 0, 0], rs=110, **{k: v for k, v in legs(0.2, 0.6).items() if k in ("ll", "ls")})), (0.20, fly), (0.42, fly), (0.65, S)])
    slam = P(S, ra=[-50, -20, 0], rf=-20, la=[-50, 20, 0], lf=-20, **torso(0, 40), ll=[-40, 0, 0], ls=30, rl=[20, 8, 0], rs=50)
    anim("fist.air", [(0, S), (0.08, P(S, ra=[-200, -10, 0], rf=-40, la=[-200, 10, 0], lf=-40, **torso(0, -16), ll=[-70, 0, 0], ls=95, rl=[-30, 8, 0], rs=85)), (0.15, slam), (0.32, slam), (0.55, S)])
    palm = P(S, ra=[-84, 0, 0], rf=-4, la=[30, 0, -24], lf=-60, **torso(-44, 20), **legs(1.0, 0.5))
    anim("fist.skill", [(0, S), (0.20, P(S, ra=[46, 0, 20], rf=-112, la=[-80, 30, 0], lf=-30, **torso(54, 6), **legs(0, 0.7))), (0.26, palm), (0.60, palm), (0.95, S)])


def build_elemental(DUR):
    """Combos of their own for the four elemental weapons (their dash, air, finishing moves come from the base class)."""
    c = lambda prev, S: chain(prev, DUR[prev], S)
    # ---- Tide Spear: a low sweep, a rising cut, two quick thrusts, a leaping crash
    S = STANCE["spear"]
    cut_r2l("tide.c1", S, 0.20, 0.62, two=True, tilt=24, power=1.15, low=0.45)
    rising("tide.c2", S, 0.20, 0.66, start=c("tide.c1", S), two=True, power=1.15)
    back = P(S, ra=[56, 0, 18], rf=-100, it=[44, 0, 0], grip=True, **torso(50, 4), **legs(-0.1, 0.3))
    out = P(S, ra=[-74, 0, 0], rf=-6, it=[82, 0, 0], grip=True, **torso(-38, 22), **legs(0.9, 0.4))
    anim("tide.c3", [(0, c("tide.c2", S)), (0.09, back), (0.15, out), (0.24, P(back, **torso(34, 6))),
                     (0.35, P(out, ra=[-88, 0, 0], it=[94, 0, 0], **torso(-44, 26), **legs(1.0, 0.45), rp=[0, 0, -3])),
                     (0.56, P(out, ra=[-90, 0, 0], it=[94, 0, 0], **torso(-46, 28), **legs(1.0, 0.45), rp=[0, 0, -3])), (0.82, S)])
    chop("tide.c4", S, 0.40, 1.05, start=c("tide.c3", S), two=True, power=1.35, hop=7)
    k = [(0, S), (0.10, P(S, ra=HS(26, 4), rf=-60, it=[0, 0, 0], grip=True, **torso(48, 4), **legs(0.2, 0.4)))] + whirl(S, 0.14, 0.46, 1, two=True, low=0.35)
    k += [(0.52, turned(back, 1)), (0.60, turned(P(out, ra=[-88, 0, 0], it=[92, 0, 0], rp=[0, 0, -5]), 1)),
          (0.92, turned(P(out, ra=[-90, 0, 0], it=[92, 0, 0], rp=[0, 0, -5]), 1)), (1.2, turned(S, 1))]
    anim("tide.skill", k)
    # ---- Azure Dragon Spear: Coiling Tide (sneak + attack). Carried through the air at the middle of the coil, the
    # wielder wheels the spear so its point is exactly where the water is being laid down (solved: tools/coilpose.py),
    # the whole body turning and tumbling with it; then the point swept down as the coil is driven into the ground.
    import coilpose
    anim("azure.coil", coilpose.keys(P, to_rig, STANCE["spear"]))
    # (the spear wheeling in figures of eight)
    fl_r = P(S, ra=HS(-128, 34), rf=-22, la=[-30, 0, -46], lf=-30, **torso(-42, 6)); fl_l = P(S, ra=HS(-10, -8), rf=-42, la=[24, 0, -40], lf=-30, **torso(42, 2)); fl_u = P(S, ra=[-172, 0, 24], rf=-26, it=[40, 0, 0], la=[-60, 0, -70], lf=-24, **torso(6, -10)); fl_d = P(S, ra=HS(-58, 60), rf=-14, la=[10, 0, -54], lf=-20, **torso(-14, 12))
    k = [(0, S)]
    for i in range(5): k += [(0.14 + 1.2 * i, fl_u), (0.36 + 1.2 * i, fl_r), (0.62 + 1.2 * i, fl_d), (0.86 + 1.2 * i, fl_l), (1.12 + 1.2 * i, P(fl_u, **torso(-8, -8)))]
    anim("azure.flow", k + [(6.4, S)])
    # letting the dragon go (and calling it down): the spear drawn back and up, then thrown out at arm's length and held there
    go = P(S, ra=[-86, 0, 0], rf=-6, it=[90, 0, 0], la=[-44, 0, -30], lf=-20, **torso(-34, 12))
    anim("azure.loose", [(0, fl_u), (0.12, P(S, ra=[-150, 0, 26], rf=-60, it=[60, 0, 0], la=[-70, 0, -24], lf=-20, **torso(36, -10))), (0.24, go), (0.62, P(go, **torso(-36, 13))), (0.9, S)])
    # 해일참 (azure.js): wound up low to the left, and the sea swept across to the right with the whole body behind it; round on into the wind-up of the next, and back, wider; the spear goes up over the head with
    # both arms, the weight on the back foot - and down and out: they lean after it, and keep it out there while the breaker runs
    G2 = dict(grip=True); low = lambda st, c, **k: P(S, **k, **legs(st, c), **G2)
    tl = low(0.5, 0.7, ra=HS(-130, 30), rf=-24, it=[0, 180, 0], **torso(-58, 14)); t1 = low(0.8, 0.8, ra=HS(-78, 6), rf=-6, it=[0, 180, 0], **torso(16, 14)); t2 = low(0.95, 0.75, ra=HS(-6, 0), rf=-28, it=[0, 180, 0], **torso(56, 6)); tr = low(0.3, 0.85, ra=HS(30, 10), rf=-70, it=[0, 0, 0], **torso(62, 2))
    t3 = low(0.9, 0.9, ra=HS(-92, 6), rf=-8, it=[0, 0, 0], **torso(-16, 18)); t4 = low(1.1, 0.85, ra=HS(-130, 24), rf=-16, it=[0, 0, 0], **torso(-62, 16)); up_ = P(S, ra=[-196, 0, 12], rf=-34, it=[30, 0, 0], **torso(16, -20), **legs(-0.1, 0.35), rp=[0, 0, 2.5], **G2); lt = P(S, ra=[-84, 0, 4], rf=-6, it=[72, 0, 0], **torso(-26, 26), **legs(1.15, 0.7), rp=[0, 0, -3], **G2)
    anim("azure.tide", [(0, S), (0.12, tl), (0.23, t1), (0.32, t2), (0.44, P(t2, **torso(60, 4))), (0.58, tr), (0.72, t3), (0.82, t4), (0.94, P(t4, **torso(-66, 16))), (1.16, up_), (1.22, P(up_, **torso(18, -23))), (1.32, lt), (1.42, P(lt, **torso(-32, 30))), (1.8, P(lt, **torso(-32, 28))), (2.05, P(S, **torso(10, 14), **legs(0.6, 0.4))), (2.3, S)])
    # 유룡: down as low as they go, the spear drawn back along the ground behind them, eyes on the foe; and away, all of them one line behind the point, and so they stay, leaning into it, while it goes through; then up from the ground with the whole of them, as it rises; and the spear drawn in, slowly, and stood
    cr = P(S, ra=[5, 0, 0], rf=-14, it=[120, 30, 0], la=[-44, 0, -20], lf=-70, **torso(-30, 62), ll=[-112, -6, -8], ls=112, rl=[22, 16, 10], rs=72, hd=[-50, 24, 0]); c0 = P(cr, **torso(-22, 40), ll=[-70, -6, -6], ls=74, rl=[14, 16, 8], rs=46, hd=[-30, 18, 0]); go = P(S, ra=[-112, 0, 6], rf=-6, it=[48, 36, 0], la=[46, 0, -30], lf=-24, **torso(-24, 60), ll=[-74, 0, -4], ls=30, rl=[52, 0, 6], rs=22, hd=[-48, 18, 0])
    lo = P(S, ra=[-20, 0, 34], rf=-16, it=[44, 44, 0], la=[-34, 0, -40], lf=-50, **torso(-44, 40), **legs(0.9, 1.3)); hi = P(S, ra=[-178, 0, 8], rf=-6, it=[80, 0, 0], la=[-128, 0, -44], lf=-24, **torso(20, -20), **legs(0.6, 0.1)); dr = P(S, ra=[-46, 0, 14], rf=-52, it=[34, 0, 0], la=[-40, 0, -14], lf=-62, **torso(-10, 14), **legs(0.6, 0.6))
    anim("azure.flow", [(0, S), (0.12, c0), (0.26, cr), (0.44, P(cr, **torso(-32, 60))), (0.58, P(cr, **torso(-38, 66))), (0.66, go), (0.90, P(go, **torso(-29, 63))), (1.16, P(go, **torso(-22, 56))), (1.40, P(go, **torso(-28, 60))), (1.55, P(go, **torso(-26, 52))), (1.75, lo), (1.95, hi), (2.25, P(hi, **torso(24, -24))), (2.35, dr), (2.55, P(dr, **torso(-12, 16))), (2.85, S)])
    anim("azure.flow_again", [(0, P(lo, **torso(-36, 50))), (0.08, cr), (0.16, go), (0.42, P(go, **torso(-26, 58))), (0.54, lo), (0.70, hi), (0.98, P(hi, **torso(24, -24))), (1.08, dr), (1.3, P(dr, **torso(-12, 16))), (1.6, S)])
    # 천해: wound up low, and the spear thrown straight up with the whole of them; they look after it, and turn with the dragon as it goes by, from the left across to the right and over their heads; down on their heels - and up, hanging there under the sea, the spear in their hand again; over, head first, the spear before them; and up from it
    hk = P(S, ra=[-176, 0, 10], rf=-6, it=[86, 0, 0], la=[-40, 0, -52], lf=-26, **torso(-14, -16), **legs(0.5, 0.35), rp=[0, 1.2, 0]); fl_ = dict(ll=[-34, 0, -6], ls=58, rl=[10, 8, 6], rs=40); st_ = P(S, ra=[-34, 0, 26], rf=-26, it=[60, 0, 0], la=[-26, 0, -30], lf=-30, **torso(20, -14), **legs(0.45, 0.35))
    hv = P(S, ra=[-190, 0, 24], rf=-34, it=[60, 0, 0], la=[-150, 0, -40], lf=-30, **torso(10, -22), **fl_); dv = P(S, ra=[-120, 0, 4], rf=-4, it=[90, 0, 0], la=[-112, 0, -10], lf=-16, **torso(-8, 66), ll=[26, 0, -4], ls=16, rl=[34, 0, 4], rs=22); im_ = P(S, ra=[-72, 0, 6], rf=-8, it=[80, 0, 0], la=[-40, 0, -50], lf=-24, **torso(-16, 40), **legs(1.05, 1.0))
    anim("azure.descent", [(0, S), (0.24, P(S, ra=[-10, 0, 24], rf=-74, it=[70, 0, 0], la=[-70, 0, -30], lf=-40, **torso(34, 24), **legs(0.7, 1.0))), (0.40, hk), (0.62, P(hk, **torso(-18, -20))), (1.05, st_), (1.6, P(st_, **torso(24, -16))), (2.2, P(st_, **torso(4, -12))), (2.75, P(st_, ra=[-40, 0, 30], **torso(-26, -20))), (3.3, P(st_, ra=[-44, 0, 32], **torso(-16, -26)))]
         + [(3.57, P(S, ra=[30, 0, 22], rf=-30, la=[34, 0, -26], lf=-30, **torso(6, 30), **legs(0.2, 1.05))), (3.77, hv), (4.12, P(hv, **torso(14, -26))), (4.43, P(hv, **torso(16, -28))), (4.57, dv), (4.87, dv), (4.97, im_), (5.2, P(im_, **torso(-18, 44))), (5.5, S)])
    ANIMS["azure.descent"]["empty"] = (0.41, 3.74)      # (the spear is in the sky)
    # the Black Dragon's: the sword raised in both hands to the sky, and it is heavy; leaned back under it, out to the left; and brought over and down with the whole of them, and they stay over it
    sk = P(S, ra=[-150, 0, 8], rf=-20, it=[80, 0, 0], la=[-168, 0, -16], lf=-22, **torso(4, -8), **legs(0.55, 0.95)); bk = P(sk, ra=[-160, 0, 2], rf=-40, it=[112, 0, 0], la=[-184, 0, -22], lf=-40, **torso(20, -20)); dn = P(S, ra=[-62, 0, 4], rf=-4, it=[36, 0, 0], la=[-60, 0, -34], lf=-16, **torso(-8, 34), **legs(1.0, 0.8))
    anim("black.heaven", [(0, S), (0.10, P(S, ra=[-30, 0, 20], rf=-60, la=[-34, 0, -40], lf=-60, **torso(14, 14), **legs(0.8, 0.8))), (0.34, sk), (0.62, bk), (0.86, P(bk, **torso(24, -23))), (1.08, dn), (1.16, P(dn, **torso(-10, 40))), (1.7, P(dn, **torso(-10, 37))), (2.1, S)])
    # ---- the Staff of Judgment (moves.js rex_staff): nothing is struck with it. It is raised, and pointed, and its beam goes from the head of it (qi.js): from the shoulder; across from the left, the free
    # hand drawn back; swung up round the head and down to level; then planted, both arms up, and thrown out at arm's length and held against the kick of it
    kick = lambda p, z: P(p, ra=[p["ra"][0] - 14 * z, p["ra"][1], p["ra"][2]], **torso(p["w"][1], p["w"][0] - 7 * z))
    s1 = P(S, ra=[-88, 0, 4], rf=-6, it=[58, 0, 0], la=[-26, 0, -40], lf=-60, **torso(-24, 8), **legs(0.35, 0.25)); s2 = P(S, ra=[-84, -14, -8], rf=-10, it=[60, 0, 0], la=[34, 0, -52], lf=-30, **torso(26, 6), **legs(0.2, 0.3)); s3 = P(S, ra=[-94, 0, 2], rf=-4, it=[62, 0, 0], la=[-84, 0, -16], lf=-14, **torso(-6, 12), **legs(0.55, 0.4)); s4 = P(S, ra=[-90, 0, 0], rf=-4, it=[66, 0, 0], la=[-88, 0, -10], lf=-10, **torso(-4, 20), **legs(1.0, 0.6))
    anim("staff.c1", [(0, S), (0.12, P(S, ra=[-128, 0, 24], rf=-58, it=[6, 0, 0], la=[-50, 0, -20], lf=-30, **torso(26, -6))), (0.2, s1), (0.27, kick(s1, 1)), (0.42, s1), (0.65, P(s1, ra=[-70, 0, 10]))])
    anim("staff.c2", [(0, c("staff.c1", S)), (0.12, P(S, ra=[-104, -46, -30], rf=-64, it=[4, 0, 0], la=[-60, 0, -10], lf=-50, **torso(-42, 0))), (0.2, s2), (0.27, kick(s2, 1)), (0.42, s2), (0.65, P(s2, ra=[-70, -8, 0]))])
    anim("staff.c3", [(0, c("staff.c2", S)), (0.14, P(S, ra=[-176, 0, 18], rf=-34, it=[-30, 0, 0], la=[-120, 0, -30], lf=-30, **torso(14, -16))), (0.24, s3), (0.31, kick(s3, 1.3)), (0.5, s3), (0.75, P(s3, ra=[-74, 0, 8]))])
    anim("staff.c4", [(0, c("staff.c3", S)), (0.2, P(S, ra=[-156, 0, 16], rf=-20, it=[92, 0, 0], la=[-164, 0, -26], lf=-20, **torso(0, -16), **legs(0.1, 0.1))), (0.42, P(S, ra=[-162, 0, 14], rf=-20, it=[100, 0, 0], la=[-172, 0, -22], lf=-14, **torso(0, -20), **legs(0.1, 0.2))), (0.54, s4), (0.62, kick(s4, 1.6)), (0.95, P(kick(s4, 0.8), **legs(1.05, 0.65))), (1.3, S)])
    anim("staff.air", [(0, S), (0.12, P(S, ra=[-170, 0, 20], rf=-24, it=[-14, 0, 0], la=[-150, 0, -26], lf=-20, **torso(0, -14))), (0.22, P(s4, **torso(-4, 30))), (0.3, P(kick(s4, 1.2), **torso(-4, 22))), (0.5, P(s4, **torso(-4, 26))), (0.75, S)])
    # ---- Azure Dragon Spear: its art, Azure Dragon Palace (sneak twice). It crouches and draws the spear far back; the
    # crescent cut and the dash; spin on spin, carried forward, the dragon forming; the last great thrust.
    draw = P(S, ra=[64, 0, 22], rf=-104, it=[44, 0, 0], grip=True, **torso(64, 2), **legs(-0.3, 0.95))
    sweep = P(S, ra=[-62, -40, -30], rf=-10, it=[82, 0, 0], grip=True, **torso(-46, 18), **legs(1.0, 0.6))
    k = [(0, S), (0.2, P(draw, **legs(-0.2, 0.7))), (0.45, draw), (0.55, sweep), (0.8, P(sweep, **legs(1.1, 0.5)))]
    run_ = P(sweep, ra=[-48, -26, -24], rf=-14, it=[70, 0, 0], grip=True)       # the charge: gliding on, spear low and trailing, leaning and turning into each bend of the river
    for i in range(25):
        t_ = 0.95 + i * 0.15; ph = ((t_ * 20 - 20) / 24) * 2 * math.pi; b = math.sin(ph)
        k.append((t_, P(run_, root=[0, 24 * b, -9 * b], **torso(-30 + 14 * b, 16), **legs(0.95 if i % 2 else 0.35, 0.55))))
    k += [(5.05, P(back, **legs(0.0, 0.75))), (5.45, P(out, ra=[-90, 0, 0], it=[94, 0, 0], rp=[0, 0, -6], **legs(1.1, 0.5))),
          (5.65, P(out, ra=[-90, 0, 0], it=[94, 0, 0], rp=[0, 0, -6])), (5.9, S)]
    anim("azure.art", k)
    # ---- Ember Dagger (docs/combat_redesign.md 2.1). Every blow is held for two or three ticks where it lands, so a
    # hit has weight even though a script cannot stop a clip; the finisher has a clip of its own for when it lands.
    S = STANCE["dagger"]
    REV = [0, 180, 0]                                         # the reverse grip
    # 1: a low stab, diving in under the guard
    lo1 = P(S, ra=[-56, 0, 0], rf=-6, it=[70, 0, 0], la=[52, 0, -30], lf=-30, **torso(-40, 30), **legs(1.0, 0.6), rp=[0, 0, -3])
    anim("ember.c1", [(0, S), (0.07, P(S, ra=[52, 0, 18], rf=-100, it=[44, 0, 0], la=[-50, 0, -20], lf=-80, **torso(46, 10), **legs(-0.1, 0.55))),
                      (0.15, lo1), (0.27, P(lo1, ra=[-59, 0, 0], **torso(-42, 32))), (0.42, S)])
    # 2: the grip flipped, a rising cut from the left hip, coming up on the toes
    up2 = P(S, ra=HS(-18, -46), rf=-26, it=REV, la=[30, 0, -36], lf=-40, **torso(44, -12), **legs(0.4, 0.0), rp=[0, 3, 0])
    anim("ember.c2", [(0, c("ember.c1", S)), (0.07, P(S, ra=HS(-150, 55), rf=-40, it=REV, **torso(-44, 28), **legs(0.5, 0.6))),
                      (0.15, P(S, ra=HS(-80, 20), rf=-10, it=REV, **torso(10, 6), **legs(0.7, 0.2))), (0.20, up2),
                      (0.31, P(up2, ra=HS(-14, -49), **torso(46, -13))), (0.47, S)])
    # 3: turning like a top round the foe, the reversed blade cutting twice
    k = [(0, c("ember.c2", S)), (0.05, P(S, ra=HS(-20, 10), rf=-50, it=REV, **torso(40, 6), **legs(0.2, 0.5)))]
    k += [(t, P(p, it=REV)) for t, p in whirl(S, 0.07, 0.31, 1, low=0.5)]
    end3 = P(S, ra=HS(-128, 24), rf=-16, it=REV, la=[40, 0, -40], lf=-30, **torso(-48, 12), **legs(0.75, 0.4))
    k += [(0.35, turned(end3, 1)), (0.47, turned(P(end3, ra=HS(-132, 26), **torso(-50, 13)), 1)), (0.67, turned(S, 1))]
    anim("ember.c3", k)
    # 4: no leap - a dagger finishes close and low: two quick stabs driven in from the hip, the grip flipped at the ear,
    # and the reversed blade plunged in with the whole body behind it
    wind = P(S, ra=[52, 0, 18], rf=-100, it=[44, 0, 0], la=[-50, 0, -20], lf=-80, **torso(46, 10), **legs(-0.1, 0.55))
    st1 = P(lo1, ra=[-68, 0, -6], **torso(-38, 26))
    draw = P(S, ra=[30, 0, 14], rf=-110, it=[44, 0, 0], la=[-30, 0, -24], lf=-70, **torso(22, 16), **legs(0.6, 0.55), rp=[0, 0, -2])
    st2 = P(lo1, ra=[-84, 0, 6], **torso(-46, 24), rp=[0, 0, -4])
    ear = P(S, ra=[-150, 0, 10], rf=-84, it=REV, la=[30, 0, -30], lf=-40, **torso(32, 4), **legs(0.8, 0.45), rp=[0, 1, -4])
    down = P(S, ra=[-42, 0, 2], rf=-10, it=[-30, 180, 0], la=[20, 0, -30], lf=-50, **torso(-8, 42), **legs(1.0, 0.85), rp=[0, 0, -6])
    held = P(down, ra=[-40, 0, 2], **torso(-8, 46), rp=[0, 0, -7])
    anim("ember.c4", [(0, c("ember.c3", S)), (0.05, wind), (0.15, st1), (0.22, draw), (0.30, st2), (0.40, ear), (0.50, down), (0.66, held),
                      (0.80, P(S, ra=[-70, 0, 10], rf=-60, it=REV, **torso(10, 20), **legs(0.5, 0.5))), (1.02, S)])
    # ...and when all five seeds go off under it: held where it landed while the fire gathers, twisted, and torn free
    anim("ember.c4_hit", [(0, down), (0.08, P(down, **torso(-6, 44), rp=[0.4, 0, -6.4])), (0.15, P(down, **torso(-10, 45), rp=[-0.4, 0, -6.6])), (0.22, P(held, **torso(-6, 47), rp=[0.4, 0, -7])), (0.30, P(held, **torso(-8, 50), rp=[0, -0.6, -8])), (0.36, P(held, ra=[-50, 0, 14], rf=-30, **torso(-2, 40))),
                          (0.46, P(S, ra=HS(-10, -30), rf=-40, it=REV, la=[40, 0, -40], lf=-30, **torso(30, 0), **legs(0.3, 0.2), rp=[0, 0, 2])), (0.72, S)])
    # late after the third: low and through the foe, the blade drawn across it, skidding to a stop behind (the script
    # puts the wielder there on the fourth tick, turned to face its back)
    skid = P(S, ra=HS(2, 0), rf=-36, it=REV, la=[30, 0, -44], lf=-20, **torso(52, 22), **legs(0.8, 0.8))
    def through(name, t0, end):
        anim(name, [(0, S), (t0 * 0.4, P(S, ra=HS(-130, 30), rf=-24, it=REV, **torso(-50, 20), **legs(0.3, 0.8), rp=[0, 0, -2])),
                    (t0, P(S, ra=HS(-118, 16), rf=-16, it=REV, la=[60, 0, -20], lf=-20, **torso(-30, 40), **legs(1.0, 0.7), rp=[0, 0, -6])),
                    (t0 + 0.05, P(S, ra=HS(-78, 3), rf=-6, it=REV, **torso(14, 30), **legs(0.9, 0.75))),
                    (t0 + 0.10, P(skid, ra=HS(-8, 0), rf=-30, **torso(48, 24))), (t0 + 0.22, skid), (end, S)])
    through("ember.graze", 0.20, 0.72)
    through("ember.dash", 0.15, 0.57)
    # the stick pulled back: a hop away, the arm cocked over the shoulder in the air, and the dagger's fire thrown down the line
    cock = P(S, ra=[-190, 0, 20], rf=-80, it=[60, 0, 0], la=[-60, 0, -10], lf=-30, **torso(40, -14), ll=[-40, 0, 0], ls=60, rl=[-10, 8, 0], rs=50, rp=[0, 4, 4])
    thrown = P(S, ra=[-64, 0, -10], rf=-4, it=[80, 0, 0], la=[60, 0, -40], lf=-20, **torso(-46, -6), **legs(-0.3, 0.55), rp=[0, 0, 6])
    anim("ember.back", [(0, S), (0.05, P(S, **torso(20, -6), **legs(-0.3, 0.5))), (0.15, cock), (0.26, P(cock, **torso(48, -16), rp=[0, 2, 5])),
                        (0.30, thrown), (0.42, P(thrown, ra=[-60, 0, -12], **torso(-48, -8))), (0.62, S)])
    # out of a dodge: up from the crouch it ended in, one stab at the throat
    low = P(S, ra=[52, 0, 18], rf=-98, it=[44, 0, 0], la=[-40, 0, -20], lf=-90, **torso(50, 12), **legs(-0.2, 0.85))
    stab = P(S, ra=[-88, 0, 0], rf=-4, it=[90, 0, 0], la=[50, 0, -30], lf=-30, **torso(-46, 26), **legs(1.0, 0.5), rp=[0, 0, -5])
    anim("ember.counter", [(0, low), (0.08, P(low, **torso(56, 14))), (0.15, stab), (0.27, P(stab, ra=[-90, 0, 0], **torso(-48, 28))), (0.47, S)])
    chop("ember.air", S, 0.15, 0.52, air=True)
    # 염익난무 (jujak.js): the arms are the wings. Unfurled: gathered in, and flung wide. Then the left thrown over and across, the whole of the body after it, on the front knee; the right; both up over the head and down; both from far behind, shut ahead
    coil = P(S, ra=[-60, 0, -46], rf=-96, la=[-60, 0, 46], lf=-96, **torso(0, 30), **legs(0.3, 0.95), rp=[0, -1, 0]); flung = P(S, ra=[14, 0, 98], rf=-8, la=[14, 0, -98], lf=-8, **torso(0, -20), **legs(0.45, 0.35))
    anim("ember.unfurl", [(0, S), (0.1, coil), (0.24, flung), (0.34, P(flung, ra=[6, 0, 104], la=[6, 0, -104], **torso(0, -14))), (0.56, S)])
    def wing_blow(name, q):
        far = (lambda **k: dict(ra=k["la"], la=k["ra"])) if q > 0 else (lambda **k: k); M_ = lambda v: [v[0], -v[1], -v[2]]
        A_ = lambda strike, other: dict(la=strike, ra=M_(other)) if q < 0 else dict(ra=M_(strike), la=other)
        back = P(S, **A_([26, 0, -104], [-30, 0, -34]), rf=-22, lf=-22, **torso(q * 52, -6), **legs(-0.25, 0.7)); over = P(S, **A_([-96, 0, -34], [34, 0, -50]), rf=-10, lf=-10, **torso(-q * 20, 16), **legs(0.8, 0.6)); past = P(S, **A_([-72, 0, 52], [44, 0, -58]), rf=-26, lf=-26, **torso(-q * 60, 24), **legs(1.0, 0.85), rp=[0, 0, -3])
        anim(name, [(0, S), (0.08, back), (0.17, over), (0.24, past), (0.36, P(past, **torso(-q * 64, 26))), (0.58, S)])
    wing_blow("ember.w1", -1); wing_blow("ember.w2", 1)
    lofty = P(S, ra=[-172, 0, 16], rf=-14, la=[-172, 0, -16], lf=-14, **torso(0, -26), **legs(0.2, 0.1), rp=[0, 2, 1]); smote = P(S, ra=[-44, 0, 20], rf=-6, la=[-44, 0, -20], lf=-6, **torso(0, 50), **legs(0.9, 1.1), rp=[0, -1, -4])
    anim("ember.w3", [(0, S), (0.12, lofty), (0.18, P(lofty, **torso(0, -30))), (0.26, smote), (0.42, P(smote, **torso(0, 54))), (0.68, S)])
    drawn = P(S, ra=[34, 0, 96], rf=-16, la=[34, 0, -96], lf=-16, **torso(0, -24), **legs(-0.2, 0.6)); shut = P(S, ra=[-92, 0, -22], rf=-6, la=[-92, 0, 22], lf=-6, **torso(0, 26), **legs(1.05, 0.7), rp=[0, 0, -4])
    anim("ember.w4", [(0, S), (0.13, drawn), (0.18, P(drawn, **torso(0, -28))), (0.28, shut), (0.46, P(shut, **torso(0, 28))), (0.72, S)])
    # and the last: reared, and then stretched out along the ground like a falcon, arms back; and up out of it with them flung open
    fly_ = P(S, ra=[58, 0, 22], rf=-4, la=[58, 0, -22], lf=-4, **torso(0, 74), ll=[34, 0, -4], ls=14, rl=[42, 0, 4], rs=20, rp=[0, 2, -4])
    anim("ember.stoop", [(0, S), (0.12, P(flung, ra=[-40, 0, 116], la=[-40, 0, -116], **torso(0, -24))), (0.26, P(S, ra=[20, 0, 60], la=[20, 0, -60], **torso(0, 40), **legs(0.5, 0.95))), (0.36, fly_), (0.86, fly_), (0.98, P(coil, rp=[0, -2, 0])), (1.12, flung), (1.5, P(flung, **torso(0, -10))), (1.8, S)])
    # the Vermilion's leap (jujak.js wings): up, and hung there with the arms spread; they beat as the Bird's wings do, twice; raised over the head; then down head first behind the blade, and up from the crouch
    hang = dict(ll=[-34, 0, -6], ls=58, rl=[10, 8, 6], rs=40)
    wide = P(S, ra=[-6, 0, 104], rf=-10, la=[-6, 0, -104], lf=-10, **torso(0, -8), **hang); beat = P(S, ra=[-48, 0, 26], rf=-14, la=[-48, 0, -26], lf=-14, **torso(0, 22), ll=[-52, 0, -6], ls=84, rl=[-20, 8, 6], rs=70); high = P(S, ra=[-10, 0, 152], rf=-16, la=[-10, 0, -152], lf=-16, **torso(0, -18), **hang)
    dive = P(S, ra=[-172, 0, 6], rf=-4, it=[84, 0, 0], la=[34, 0, -30], lf=-10, **torso(-14, 64), ll=[26, 0, -4], ls=16, rl=[34, 0, 4], rs=22); down = P(S, ra=[-70, 0, 14], rf=-16, it=[70, 0, 0], la=[40, 0, -58], lf=-20, **torso(-22, 40), **legs(1.0, 0.95))
    anim("ember.wings", [(0, S), (0.08, P(S, ra=[36, 0, 22], rf=-20, la=[36, 0, -22], lf=-20, **torso(0, 26), **legs(0.2, 0.9))), (0.3, P(wide, ra=[-30, 0, 60], la=[-30, 0, -60])), (0.6, wide), (0.9, P(wide, ra=[-4, 0, 118], la=[-4, 0, -118])), (1.06, beat), (1.36, wide), (1.5, P(wide, ra=[-4, 0, 124], la=[-4, 0, -124])), (1.66, beat), (2.0, high), (2.16, high), (2.26, dive), (2.4, dive), (2.46, down), (2.8, P(down, **torso(-24, 44))), (3.1, S)])
    # ---- Storm Blade: lunging thrust, rising cut, chop, two full turns, flashing dash
    S = STANCE["onehand"]
    thrust("storm.c1", S, 0.20, 0.60, power=1.15)
    rising("storm.c2", S, 0.20, 0.62, start=c("storm.c1", S), power=1.1)
    chop("storm.c3", S, 0.25, 0.70, start=c("storm.c2", S), power=1.1)
    k = [(0, c("storm.c3", S)), (0.06, P(S, ra=HS(24, 6), rf=-66, **torso(46, 4), **legs(0.2, 0.35)))] + whirl(S, 0.09, 0.50, 2, low=0.3)
    k += [(0.60, turned(P(S, ra=HS(-128, 22), rf=-18, **torso(-44, 12), **legs(0.7, 0.3)), 2)), (0.85, turned(S, 2))]
    anim("storm.c4", k)
    lo = P(S, ra=[56, 0, 20], rf=-104, it=[46, 0, 0], la=[-60, 30, 0], lf=-60, **torso(58, 6), **legs(-0.1, 0.7), rp=[0, 0, 2])
    fl = P(S, ra=[-80, 0, -2], rf=-2, it=[86, 0, 0], la=[40, 0, -34], lf=-40, **torso(-50, 30), **legs(1.0, 0.55), rp=[0, 0, -7])
    anim("storm.c5", [(0, c("storm.c4", S)), (0.18, lo), (0.26, P(lo, **torso(62, 6))), (0.30, fl), (0.62, P(fl, **torso(-52, 32))), (0.95, S)])
    # ---- Frost Greatsword: a wide cut, the backswing, a leaping overhead
    S = STANCE["heavy"]
    cut_r2l("frost.c1", S, 0.40, 1.10, two=True, tilt=10, power=1.3, low=0.3)
    cut_l2r("frost.c2", S, 0.35, 1.05, start=c("frost.c1", S), two=True, tilt=10, power=1.3, low=0.3)
    chop("frost.c3", S, 0.55, 1.40, start=c("frost.c2", S), two=True, power=1.4, hop=9)
