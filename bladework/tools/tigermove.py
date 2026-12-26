"""The White Tiger's performance in the Lord of the Mountain (산군 강림, BP/scripts/tiger.js apex): one unbroken piece of acting, 6.8 seconds, worked out here joint by joint.

  0.00  on the summit of the peak that has come up with it (tools/gods3d.py tiger_peak): low, the haunches gathering; it takes its time over that (LEAD)
  0.45  the leap: thrown by the hind legs, drawn out long, gathered at the top, the forepaws reaching down for the ground
  1.60  the landing: forepaws, then hind; the chest sinks between the shoulder blades, the back folds and lets the weight through to the haunches
  2.50  the blow: the weight goes back and to the left, the right paw is drawn up and out; the shoulders turn before the arm does; it rakes across and down
  2.90  two slow steps toward them, low, the head never moving
  3.45  the roar: a breath in, head back; then out, low and forward, the whole of it shaking
  5.10  gone: it gathers, and springs over them all, and the wind takes it apart in the air (tools/burnaway.py)

A foot that is on the ground stays where it is on the ground: the legs are worked back from the feet, shoulder blade to toe. The head keeps its eyes on what it
is after whatever the body does. The tail is a rope with some stiffness in it, thrown about by the hips. No joint anywhere is keyed by hand to jump.

    python3 tools/tigermove.py out.png [t0 t1]        the film of it, and in figures: how far feet slide, how sharply joints turn
"""
import math, sys
from types import SimpleNamespace
import numpy as np
import baekho3d as BK, dragon3d as D
from beastmove import curve, ss, R, angles, unit, Rig, bake, basis, turned, unwrap, least

LIFE, LAND, HIT, ROAR, OFF = 6.45, 1.60, 2.55, 3.5, 5.10        # (s: BP/scripts/tiger.js TIGER has the same)
SUMMIT, LEAD, RISE = 45.0, 0.36, 0.34                             # (units; s: how much longer it crouches there than the clock below says; how long the peak takes to come up)
def clock(t):
    """The seconds of the model's life -> those of the acting: slow at first, and from then on LEAD behind."""
    t = np.asarray(t, float); a, b = 0.26, 0.26 + LEAD; u = np.clip(t / b, 0, 1); return np.where(t < b, a * (u + (1 - a / b) * 0 - (1 - b / a) * u * u * (u - 1)), t - LEAD)
GONE = (5.62, 6.38)                                                # (the wind takes it)
V = lambda *a: np.array(a, float)
SIDE = {"L": -1, "R": 1}                                             # (as it is seen: its left is at -x)

def solve(dt=1 / 60):
    D.build() if not D.BONES else None
    T = np.arange(0, LIFE + 1e-6, dt); n = len(T); G = Rig(D.BONES); P = G.P; c = lambda *k, soft=0.045: curve(list(k), T, soft)
    # ---- the whole of it: how high, how far along (+ behind the place it lands), its pitch (+ nose up), roll, and turn (+ to its right)
    # (a leap: `PUSH` seconds with the hind feet still on the ground, gaining on it all the while; then it falls as anything falls)
    g, PUSH = 236.0, 0.21; y1, tf = SUMMIT, LAND - 0.45; v1 = (0.5 * g * tf ** 2 - y1) / (tf + PUSH / 2); v2 = 190.0
    def leap(t0, y0, v): q = T - t0; return np.where(q < -PUSH, y0, np.where(q < 0, y0 + 0.5 * v / PUSH * (q + PUSH) ** 2, y0 + 0.5 * v * PUSH + v * q - 0.5 * g * q * q))
    y = np.where(T < LAND, leap(0.45, y1, v1), np.where(T < OFF - PUSH, 0, leap(OFF, 0, v2))); y = np.where((T >= LAND) & (T < OFF - PUSH), 0, y); k = np.exp(-0.5 * (np.arange(-9, 10) * dt / 0.035) ** 2); k /= k.sum(); y = np.convolve(np.pad(y, 9, "edge"), k, "valid")
    z = c((0, 57), (0.24, 58.5), (0.45, 52), (LAND, 3), (1.95, 0), (LIFE, 0), soft=0.07); q_ = np.clip(T - OFF + PUSH, 0, None); z = z + c((0, 0), (2.82, 0), (3.42, -6.5), (LIFE, -6.5), soft=0.09) - 92 * np.where(q_ < PUSH, q_ ** 2 / 2 / PUSH, q_ - PUSH / 2)
    size = np.ones(n)
    dy = c((0, -7), (0.25, -10), (0.42, -2), (0.55, 0), (1.45, 0), (1.62, -1), (1.86, -10.5), (2.10, -7.0), (2.36, 1.5), (HIT + 0.09, -8.5), (2.85, -4.5), (3.2, -2.6), (3.42, -1.2), (3.64, -4.5), (3.95, -6.2), (4.3, -4.0), (4.5, -2.5), (4.86, -8.2), (OFF + 0.08, -1.0), (5.3, 0), (LIFE, 0))
    dy = dy - 1.5 * np.sin(2 * np.pi * (T - 3.47) / 0.52) * ss((T - 3.5) / 0.15) * (1 - ss((T - 4.1) / 0.4))      # (and the shoulders and elbows take it)
    dz = c((0, 0), (1.55, 0), (1.80, -5), (2.08, 1), (2.36, 6.5), (HIT + 0.06, -5.5), (2.9, -3), (3.4, -0.5), (3.68, -6), (4.15, -8.5), (4.45, -4), (4.86, 4.0), (OFF + 0.04, -2), (5.3, 0), (LIFE, 0))
    pitch = c((0, 4), (0.28, 9), (0.48, 27), (0.75, 17), (1.02, -4), (1.36, -27), (1.60, -19), (1.80, -6), (2.0, 5), (2.37, 31), (HIT + 0.09, -5), (2.95, 0), (3.4, 6), (3.66, -4.5), (4.4, -2), (4.96, 7), (OFF + 0.07, 27), (5.5, 21), (5.9, 2), (LIFE, -16))
    dx = c((0, 0), (2.80, 0), (3.0, 1.7), (3.3, -1.3), (3.55, 0), (LIFE, 0), soft=0.07)          # (each step is taken from over the feet that stand)
    roll = c((0, 0), (1.6, 0), (2.1, 0), (2.38, -7), (HIT + 0.02, 6.5), (2.8, 3), (3.02, 3.4), (3.3, -2.4), (3.55, 0), (LIFE, 0)); turn = c((0, 0), (2.05, 0), (2.38, 9), (HIT + 0.04, -13), (2.85, -6), (3.3, 0), (LIFE, 0))
    # ---- the back: it bows (+) and hollows (-); the shoulders turn before the hips
    bow = c((0, 20), (0.30, 26), (0.52, -10), (0.72, -15), (1.02, 14), (1.30, 4), (1.62, -9), (1.84, 15), (2.08, 8), (2.36, -12), (HIT + 0.07, 13), (2.95, 2), (3.4, -7), (3.62, 7), (4.4, 4), (4.96, 21), (OFF + 0.08, -10), (5.42, -17), (5.8, 12), (LIFE, 8))
    twist = c((0, 0), (2.08, 0), (2.36, 13), (HIT + 0.03, -22), (2.85, -9), (3.3, 0), (3.6, 0), (LIFE, 0)); lean = c((0, 0), (2.08, 0), (2.36, -6), (HIT, 8), (2.9, 2), (3.3, 0), (LIFE, 0)); breath = 1.0 * np.sin(2 * np.pi * T / 1.25)
    shake = lambda a, f, p=0.0: a * np.sin(2 * np.pi * f * T + p) * (ss((T - 3.55) / 0.15) * (1 - ss((T - 4.15) / 0.35)))
    # ---- where it looks: the head's own pitch and turn, whatever is under it; and its jaw
    hp = c((0, -8), (0.45, -5), (0.8, -13), (1.3, -24), (1.62, -12), (1.86, -4), (2.34, 6), (HIT, -15), (2.9, -8), (3.2, 2), (3.44, 24), (3.62, -7), (4.25, -4), (4.6, -7), (4.96, 5), (5.2, 20), (5.7, 2), (LIFE, -12)) + shake(1.1, 9)
    ht = c((0, 0), (2.0, 0), (2.36, -5), (HIT + 0.05, 12), (2.9, 5), (3.3, 0), (3.7, -4), (4.1, 5), (4.5, 0), (LIFE, 0)) + shake(0.9, 7.3, 1); hr = c((0, 0), (2.1, 0), (2.4, 6), (HIT, -6), (3, 0), (LIFE, 0)) + shake(1.2, 8.1, 2)
    jaw = c((0, 4), (0.4, 14), (1.2, 18), (1.7, 5), (2.3, 10), (HIT, 26), (2.9, 8), (3.3, 9), (3.47, 20), (3.62, 43), (4.1, 40), (4.42, 13), (4.7, 5), (5.1, 20), (5.6, 14), (LIFE, 8)) + shake(1.6, 10); ear = c((0, -14), (1.7, -14), (2.0, -4), (HIT, -22), (3.0, -4), (3.5, -26), (4.3, -22), (4.7, 0), (5.1, -16), (LIFE, -16))
    # ---- the feet. On the ground: (t down, t up, x, z). In the air: where they hang below the body, bone by bone given, as offsets from where they stand
    toe = {q + s: P[f"toes{q}{s}"].copy() for q in "FH" for s in "LR"}; home = {"FL": V(-8.2, 2.2, -13), "FR": V(8.2, 2.2, -10), "HL": V(-8.0, 2.2, 22), "HR": V(8.0, 2.2, 26)}
    down = {"FL": [(LAND + 0.05, 2.05, -8.6, -15), (2.68, 2.88, -8.6, -15), (3.18, OFF - 0.22, -8.6, -22)], "FR": [(LAND, 1.95, 8.6, -11), (2.80, OFF - 0.26, 6.0, -23)], "HL": [(LAND + 0.20, OFF - 0.05, -8.6, 18)], "HR": [(LAND + 0.25, 3.16, 8.6, 25), (3.46, OFF - 0.08, 8.6, 18)]}
    air = {}                                                       # (offsets from home, carried by the body: forward is -z)
    for s, l in (("L", 0.0), ("R", 0.035)):
        air["F" + s] = c((0, V(0, 6, -2)), (0.30 + l, V(0, 7, 3)), (0.62 + l, V(0, 17, -25)), (1.0 + l, V(0, 13, -13)), (1.35 + l, V(0, 4, -17)), (1.6, V(0, 0, -7)), (2.36, V(0, 9, -9)), (2.7, V(0, 1, -5)), (4.86, V(0, 2, -4)), (5.28 + l, V(0, 19, -25)), (5.75 + l, V(0, 14, -12)), (LIFE, V(0, 6, -17)), soft=0.05)
        air["H" + s] = c((0, V(0, 6, 0)), (0.28, V(0, 7, 4)), (0.5 + l, V(0, 0, 19)), (0.72 + l, V(0, 9, 27)), (1.08 + l, V(0, 12, -2)), (1.45 + l, V(0, 7, -9)), (1.8, V(0, 1, -5)), (5.04, V(0, 0, 14)), (5.40 + l, V(0, 7, 28)), (5.9 + l, V(0, 12, 3)), (LIFE, V(0, 8, 0)), soft=0.05)
    bend = {k_: c(*v) for k_, v in {"F": ((0, 0), (0.4, 40), (0.62, 24), (0.95, 58), (1.3, 6), (1.6, 0), (2.05, 6), (2.34, 46), (2.62, 4), (2.8, 0), (4.86, 0), (5.24, 38), (5.7, 60), (LIFE, 30)), "H": ((0, 0), (0.46, 52), (0.75, 66), (1.1, 26), (1.5, 4), (1.8, 0), (4.9, 0), (5.10, 42), (5.32, 78), (5.55, 76), (5.95, 38), (LIFE, 26))}.items()}
    # the blow: the right forepaw's own way through the air, 2.12 to 2.72
    arm = c((1.95, V(8.6, 2.2, -11)), (2.10, V(9.5, 12, -15)), (2.28, V(11.5, 32, -27)), (2.40, V(14.5, 39, -34)), (2.49, V(16.5, 30, -37)), (2.57, V(17.5, 16.0, -36.5)), (2.67, V(14, 5.5, -31)), (2.80, V(6.0, 2.2, -23)), soft=0.03); armb = c((0, 0), (1.95, 0), (2.14, 34), (2.38, -10), (HIT, -30), (2.70, 6), (2.80, 0), (LIFE, 0), soft=0.035)
    heave = 5.2 * np.sin(2 * np.pi * (T - 3.55) / 0.52) * ss((T - 3.5) / 0.15) * (1 - ss((T - 4.1) / 0.4))
    want_y = c((0, 5), (0.5, -4), (1.0, 6), (1.6, 14), (2.1, 6), (HIT, 0), (3.0, 7), (3.6, 15), (4.5, 6), (5.1, 0), (5.6, 8), (LIFE, 6)); want_x = 9 * np.sin(2 * np.pi * T / 1.7) + c((0, 0), (2.36, -16), (2.6, 20), (3.1, 0), (LIFE, 0))
    return act(SimpleNamespace(T=T, n=n, G=G, c=c, size=size, dx=dx, dy=dy, dz=dz, y=y, z=z, pitch=pitch, roll=roll, turn=turn, bow=bow, twist=twist, lean=lean, breath=breath, heave=heave, hp=hp, ht=ht, hr=hr, jaw=jaw, ear=ear, home=home, down=down, air=air, bend=bend, arm=arm, armb=armb, want_x=want_x, want_y=want_y,
        floor=(LAND - 0.1, OFF), reach=(1.95, 2.80), held=(2.02, 2.66), hook=([1.95, 2.2, 2.4, HIT, 2.70, 2.80], [0, 18, -34, -30, 6, 0]), step=(4.5, 3.5), eased=2, armed=2))

def act(m):
    """The acting worked out, foot to shoulder blade to tail, from what a performance lays down (solve, above; tools/tigerking3d.py): where its trunk goes, where each foot stands and when, where the head looks.
    floor: from when to when it is on the ground; reach: the right forepaw goes its own way (arm, armb), held: with the elbow under it, hook: its toes; step: how high the feet are lifted; eased: the feet that come down before this are slower to it."""
    T, n, G, c, size, dx, dy, dz, y, z, pitch, roll, turn, bow, twist, lean, breath, heave, hp, ht, hr, jaw, ear, home, down, air, bend, arm, armb, want_x, want_y = (m.T, m.n, m.G, m.c, m.size, m.dx, m.dy, m.dz, m.y, m.z, m.pitch, m.roll, m.turn, m.bow, m.twist, m.lean, m.breath, m.heave, m.hp, m.ht, m.hr, m.jaw, m.ear, m.home, m.down, m.air, m.bend, m.arm, m.armb, m.want_x, m.want_y); P = G.P; dt = T[1] - T[0]
    rot = {}; foot = {k_: np.zeros((n, 3)) for k_ in home}; plant = {k_: np.zeros(n) for k_ in home}; short = np.zeros((n, 4)); J = {}; body = np.zeros((n, 3)); put = lambda b, i, M: rot.setdefault(b, np.zeros((n, 3))).__setitem__(i, angles(M)); hipM = []; tailR = []; loose = {}; last = {}
    for i, t in enumerate(T):
        S = size[i]; G.root("tiger"); G.root("body", R(-pitch[i], -turn[i], roll[i]), (dx[i], y[i] + dy[i], z[i] + dz[i]), S); body[i] = (dx[i], y[i] + dy[i], z[i] + dz[i]); B = lambda b, M: (G.turn(b, M), put(b, i, M)); put("body", i, R(-pitch[i], -turn[i], roll[i]))
        B("chest", R(0.55 * bow[i] + breath[i] * 0.5 + heave[i], -twist[i] * 0.6, lean[i] * 0.6)); B("hips", R(-0.62 * bow[i], twist[i] * 0.45, -lean[i] * 0.4))
        # the neck and the head share between them what turns the eyes where they are wanted
        want = R(-hp[i], -ht[i], hr[i]); a = angles(G.dirs("chest").T @ want); a = np.clip(a, -62, 62); B("neck", R(*(a * 0.55))); B("head", G.dirs("neck").T @ want); B("jaw", R(jaw[i], 0, 0)); [B("ear" + s, R(ear[i] * 0.7, 0, -SIDE[s] * ear[i] * 0.5)) for s in "LR"]
        for q, (f, spots) in enumerate(down.items()):
            s, front = f[1], f[0] == "F"; w = 0.0; spot = None
            for t0, t1, x_, z_ in spots:
                k_ = float(ss((t - t0 + (0.27 if t0 < m.eased else 0.17)) / (0.27 if t0 < m.eased else 0.17)) * (1 - ss((t - t1) / 0.13)))
                if k_ > w: w, spot = k_, V(x_, 2.2, z_)
                if t0 <= t <= t1: plant[f][i] = 1
            # hanging from the body: from where it stands under it
            free = False; A_ = G.at("body", home[f] + air[f][i]); ph = bend[f[0]][i]
            goal = A_ if spot is None else A_ * (1 - w) + spot * w
            if f == "FR" and m.reach[0] <= t <= m.reach[1]: goal = arm[i]; ph = armb[i]; w = 1.0; free = True
            elif step := next(((a_, b_) for a_, b_ in zip(spots, spots[1:]) if a_[1] < t < b_[0] and b_[0] - a_[1] < 0.35), None): a_, b_ = step; u = float((t - a_[1]) / (b_[0] - a_[1])); e = float(ss(u)); goal = V(a_[2], 2.2, a_[3]) * (1 - e) + V(b_[2], 2.2, b_[3]) * e + V(0, m.step[0 if front else 1] * math.sin(math.pi * u) ** 1.4, 0); ph = 26 * math.sin(math.pi * u) ** 1.5 * (1 - 0.5 * u); w = 1.0; free = True
            else:                                                    # it comes off the ground from the heel, over the toes
                lift = max([float(ss((t - t1 + (0.20 if front else 0.27)) / (0.20 if front else 0.27))) for q_, (_, t1, *_) in enumerate(spots) if t < t1 + 0.4 and not (q_ + 1 < len(spots) and spots[q_ + 1][0] - t1 < 0.35) and not (f == "FR" and t1 < m.armed)] or [0.0]); ph = ph * (1 - w) + w * lift * (34 if front else 40); 
            if t > spots[-1][1]:                                     # let go of the ground for the last time: it goes on as it was going, and only then where the leap would have it
                bo = G.at("body", V(0, 0, 0)); bm = np.stack([G.at("body", v_) - bo for v_ in np.eye(3)], 1); loc = lambda q_: np.linalg.solve(bm, q_ - bo); H_ = home[f] + air[f][i]
                if f not in loose: d1, d0, p1 = last[f]; loose[f] = (t - dt, d1, (d1 - d0) / dt, p1 - bend[f[0]][i]); 
                tb, d_, v_, pd = loose[f]; a_ = t - tb; tau = 0.085 if front else 0.10; goal = G.at("body", H_ + (d_ + (v_ + d_ / tau) * a_) * math.exp(-a_ / tau)); ph = bend[f[0]][i] + pd * (1 + a_ / 0.07) * math.exp(-a_ / 0.07)
            elif t > spots[-1][1] - 0.1: bo = G.at("body", V(0, 0, 0)); bm = np.stack([G.at("body", v_) - bo for v_ in np.eye(3)], 1); last[f] = (np.linalg.solve(bm, goal - bo) - home[f] - air[f][i], last.get(f, (goal * 0,))[0], ph)
            goal = V(goal[0], max(goal[1], 2.2), goal[2]) if m.floor[0] - 0.02 < t < m.floor[1] + 0.1 else goal
            pw, tw = f"paw{f}", f"toes{f}"; yawed = R(0, -turn[i] * (1 - w), 0); F = (R(-pitch[i] * (1 - w), 0, 0) if w < 1 else np.eye(3)) @ yawed @ R(ph, 0, 0) if w < 1 else R(ph, 0, 0); ank = goal + F @ ((P[pw] - P[tw]) * S)      # (F: how the foot itself is turned; ankle from it)
            if front:
                sk = float(ss((t - m.held[0]) / 0.22) * (1 - ss((t - m.held[1]) / 0.24))) if f == "FR" else 0.0      # (the arm held out before it: the elbow hangs under it)
                sh = P["legF" + s]; to = G.W["chest"][0].T @ (ank - G.at("chest", sh)) / S / S; slide = max(-20, min(20, (-to[2] - 4) * 0.62)); B("scapF" + s, R(-slide, 0, 0))                          # (the shoulder blade goes with the arm)
                a_, b_, sh_ = G.two("legF" + s, "shinF" + s, P[pw], ank, S, tuple(V(SIDE[s] * 0.12, 0.1, 1) * (1 - sk) + V(0.55, -1.0, 0.25) * sk)); put("legF" + s, i, a_); put("shinF" + s, i, b_); par = "shinF" + s
            else:
                hk, ft = P["footH" + s], P[pw]; hip = G.at("hips", P["legH" + s]); L = np.linalg.norm(ank - hip) / S; reach = np.linalg.norm(P["shinH" + s] - P["legH" + s]) + np.linalg.norm(hk - P["shinH" + s]); ext = max(0, min(1, (L - 17) / 13)); back = (ank - hip)[2] / S      # (the more the leg is drawn out, the straighter the hock stands)
                m0 = hk - ft; an = math.degrees(math.atan2(m0[2], m0[1])); lean_ = 44 - 26 * ext + 0.55 * ph - 0.35 * (back - 2); lean_ = 41 + 37 * math.tanh((lean_ - 41) / 37); hock = ank + (R(-(lean_ - an), 0, 0) @ m0) * S
                a_, b_, sh_ = G.two("legH" + s, "shinH" + s, hk, hock, S, (SIDE[s] * 0.16, 0.25, -1)); put("legH" + s, i, a_); put("shinH" + s, i, b_); par = "shinH" + s; M = G.dirs(par).T @ basis(unit(ank - G.at(par, hk)), V(1, 0, 0)) @ basis(ft - hk, V(1, 0, 0)).T; B("footH" + s, M); par = "footH" + s
            B(pw, G.dirs(par).T @ F); short[i, q] = sh_ / S * w; tl = 0 if free else -max(0, ph) * w; curl = (1 - w) * (22 * math.sin(2.2 * t) * 0.2 + 12); 
            if f == "FR" and m.reach[0] <= t <= m.reach[1]: tl = 0; curl = float(np.interp(t, *m.hook))
            B(tw, R(tl + curl, 0, 0)); foot[f][i] = G.at(tw, P[tw])
        hipM.append((G.dirs("hips"), G.at("hips", P["tail0"]), S))
    # ---- the tail: eight joints of a heavy rope that would like to hang as it does at rest, each stiffer than the next; the hips throw it
    names = [f"tail{k}" for k in range(8)]; pts = [P[k] for k in names] + [P["tail7"] + V(0, 4.0, 3.2)]; seg = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]; rest = [b - a for a, b in zip(pts, pts[1:])]; sub = 8; h = dt / sub
    M, p0, S = hipM[0]; X = [p0]; [X.append(X[-1] + M @ r * S) for r in rest]; X = np.array(X); Vv = np.zeros_like(X)
    for i in [0] * 40 + list(range(n)):
        A, B_ = hipM[max(0, i - 1)], hipM[i]
        for q in range(sub):
            u = (q + 1) / sub; M = A[0] * (1 - u) + B_[0] * u; M = basis(M[:, 2], M[:, 1])[:, [2, 1, 0]] * [1, 1, 1]; M = np.stack([np.cross(M[:, 1], M[:, 2]), M[:, 1], M[:, 2]], 1); p = A[1] * (1 - u) + B_[1] * u; S = A[2] * (1 - u) + B_[2] * u
            F = M; old = X.copy(); X[0] = p; Vv[0] = (p - old[0]) / h
            for k in range(8):
                w_ = R(want_y[i] * 0.42, want_x[i] * (0.18 + 0.10 * k), 0); aim = unit(F @ w_ @ rest[k]) * seg[k] * S; om = 24 - 1.5 * k; Vv[k + 1] += h * (om * om * (X[k] + aim - old[k + 1]) - 2.0 * om * (Vv[k + 1] - Vv[k]) + V(0, -70, 0)); X[k + 1] = old[k + 1] + Vv[k + 1] * h; d = X[k + 1] - X[k]; X[k + 1] = X[k] + unit(d) * seg[k] * S
                if m.floor[0] < T[i] < m.floor[1] and X[k + 1][1] < 9: X[k + 1][1] += (4 + 5 * math.exp((min(X[k + 1][1], 9) - 9) / 5) - X[k + 1][1]) * 0.045
                F = least(F @ rest[k], X[k + 1] - X[k]) @ F
            Vv = (X - old) / h
        F = B_[0]
        for k, nm in enumerate(names): W = least(F @ rest[k], X[k + 1] - X[k]) @ F; put(nm, i, F.T @ W); F = W
    return T, rot, body, size, foot, plant, short

ORDER = ("FL", "FR", "HL", "HR")
def animation():
    Ti, rot, body, size, *_ = solve(1 / 60); T = np.arange(0, Ti[-1] + LEAD, 1 / 30); q = clock(T); at = lambda v: np.stack([np.interp(q, Ti, v[:, j]) for j in range(v.shape[1])], 1); rot = {n_: at(unwrap(v)) for n_, v in rot.items()}; body = at(body); u = np.clip(T / RISE, 0, 1); body[:, 1] -= (SUMMIT + 22) * (1 - u) ** 3; k = slice(None); bones = bake(T, rot, {"body": body}); bones["tiger"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}
    for n, v in BK.extra.items(): bones.setdefault(n, v)
    return {"format_version": "1.8.0", "animations": {"animation.bw.tiger_art.live": {"animation_length": round(float(T[k][-1]), 3), "loop": "hold_on_last_frame", "bones": {n: v for n, v in bones.items() if n in D.BONES}}}}

def check():
    T, rot, body, size, foot, plant, short = solve(1 / 60); dt = T[1]; print("feet: how far each slides while it stands (units; 16 = a block at size 1), and how short the leg falls of it")
    for q, f in enumerate(ORDER):
        on = plant[f] > 0; d = np.linalg.norm(np.diff(foot[f], axis=0), axis=1)[on[1:] & on[:-1]]; print(f"  {f}  {d.max():.2f} a frame, {d.sum():.1f} in all;  short {short[on, q].max():.2f}")
    W = []
    for n, v in rot.items():
        w = turned(v) / dt; ac = np.linalg.norm(np.diff(w, axis=0), axis=1) / dt; i = int(ac.argmax()); e = np.abs(np.diff(unwrap(v), axis=0)).max(); W.append((ac.max(), n, np.linalg.norm(w, axis=1).max(), T[i], e))
    print("joints that turn most sharply (deg/s2, bone, deg/s, when, most any one angle moves in a frame):"); [print("  %9.0f  %-9s %6.0f  %.2f  %.1f" % q) for q in sorted(W, reverse=True)[:14]]
    a = np.diff(body, 2, axis=0) / dt / dt; print("body: sharpest change of speed %.0f units/s2 at %.2f" % (np.abs(a).max(), T[np.abs(a).max(1).argmax()]))

def film(path, times, cols=6, yaw=90, pitch=6, sz=(420, 300), sc=2.4):
    from PIL import Image, ImageDraw
    from multiprocessing import Pool
    global _S; tex = D.build()[0]; T, rot, body, size, foot, plant, short = solve(1 / 60); _S = (tex, T, rot, body, size, yaw, pitch, sz, sc)
    with Pool() as p: ims = p.map(_shot, times)
    o = Image.new("RGB", (cols * sz[0], -(-len(ims) // cols) * sz[1])); [o.paste(m, (i % cols * sz[0], i // cols * sz[1])) for i, m in enumerate(ims)]; o.save(path)
def _shot(t):
    from PIL import ImageDraw
    tex, T, rot, body, size, yaw, pitch, sz, sc = _S; i = min(len(T) - 1, int(round(t / T[1]))); pose = {n: tuple(v[i]) for n, v in rot.items()}; pose[("scale", "body")] = size[i]; VV, U, Q = D.posed(pose); VV = VV + body[i]
    # the ground, a line every block or so
    n0 = len(VV); g = []; gq = []
    for k in range(-8, 9): z = k * 20.0; b = n0 + len(g); g += [[-60, -0.6, z - 0.7], [60, -0.6, z - 0.7], [60, -0.6, z + 0.7], [-60, -0.6, z + 0.7]]; gq.append([b, b + 1, b + 2, b + 3])
    VV = np.concatenate([VV, np.array(g)]); U = np.concatenate([U, np.zeros((len(g), 2)) + U[Q[0][0]]]); Q = np.concatenate([Q, np.array(gq)])
    m = D.render(VV, U, Q, tex, yaw, pitch, sc, sz, np.array([0, 38.0, 14 + body[i][2] * 0.55]), ss=1); ImageDraw.Draw(m).text((6, 4), f"{t:.2f}", fill=(255, 230, 120)); return m
if __name__ == "__main__":
    check()
    if len(sys.argv) > 1: a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, LIFE - 0.1); film(sys.argv[1], np.linspace(a, b, 36), yaw=float(sys.argv[4]) if len(sys.argv) > 4 else 90, pitch=10)
