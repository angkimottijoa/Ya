"""How the long beasts fly (용과 뱀의 움직임): the Azure Dragon's descent (청룡 강림, descent.js) and the Black Tortoise's serpent in the Eye of Stone (석화의 눈, hyeonmu.js),
each one unbroken flight, worked out here joint by joint and laid down as one animation (tools/beastmove.py).

A beast like this swims: its head goes from side to side along its way, and every part of its body passes through the place the part before it was in - and the
further back, the wider it lashes. It leans into its turns, gathers way going down and spends it climbing. Nothing of it is ever sudden, for the head is a heavy
thing on a long neck; and where it goes straight up or down it does not spin about itself.

    python3 tools/flightmove.py azure out.png        the film of it, and in figures how smooth it is
    python3 tools/flightmove.py --data               BP/scripts/flights.js: where its head is at every tick, for what the script does round it
"""
import json, math, os, sys
import numpy as np
from beastmove import curve, ss, R, angles, unit, Rig, bake, turned, unwrap, basis, least

V = lambda *a: np.array(a, float); HERE = os.path.dirname(os.path.abspath(__file__)); TAU = 2 * math.pi
def spline(P, step=0.1):
    """A cubic B-spline through the neighbourhood of the points (flow.js Way), told at every `step` blocks."""
    P = [np.asarray(p, float) for p in P]; P = np.array([P[0], P[0], *P, P[-1], P[-1]]); o = []
    for i in range(len(P) - 3):
        t = np.linspace(0, 1, 60, endpoint=False)[:, None]; o.append((1 - t) ** 3 / 6 * P[i] + (3 * t ** 3 - 6 * t ** 2 + 4) / 6 * P[i + 1] + (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) / 6 * P[i + 2] + t ** 3 / 6 * P[i + 3])
    o = np.concatenate(o); return even(o, step)
def even(o, step):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]); keep = np.concatenate([[True], np.diff(s) > 1e-6]); s, o = s[keep], o[keep]; q = np.arange(0, s[-1], step); return np.stack([np.interp(q, s, o[:, k]) for k in range(3)], 1)
def soft(o, w, step=0.1):
    n = int(3 * w / step); k = np.exp(-0.5 * (np.arange(-n, n + 1) * step / w) ** 2); k /= k.sum(); p = np.concatenate([o[0] + (o[0] - o[1]) * np.arange(n, 0, -1)[:, None], o, o[-1] + (o[-1] - o[-2]) * np.arange(1, n + 1)[:, None]]); return np.stack([np.convolve(p[:, c], k, "valid") for c in range(3)], 1)

# ---------------------------------------------------------------- the two flights. Blocks; x to the wielder's right, y up, z the way they face
def azure():
    """Middle: the middle of the ring it flies, 2.5 beyond the field's (descent.js hub), on the ground."""
    size, rnd, top, bulk = 1.35, 12.1, 21.0, 2.16; by = 2.1 * bulk + 0.4; near0 = -math.pi / 2; SP, CL = 3.9, 3.5; a0 = near0 - SP * 0.72; rise = a0 - 0.45; sm = lambda x: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, x)))
    on = lambda a, q, y: V(-math.cos(a) * q, y, math.sin(a) * q); foot = on(rise - 0.12, rnd * 1.34, 0)
    P = [foot + V(0, y, 0) for y in (-52, -40, -28, -18, -9)] + [foot, on(rise, rnd * 1.24, top * 0.5), on(a0 - 0.42, rnd * 1.1, top * 0.88)]; out = len(P) - 3
    n = 13; P += [on(a0 + SP * u, rnd, top - 1 + (by - top + 1) * sm(u * 1.28) + (6 * (u - 0.8) if u > 0.8 else 0)) for u in np.arange(n + 1) / n]; m = 6; P += [on(a0 + SP + CL * u, rnd, by + 1.2 + (top + 3 - by) * sm(u * 1.02)) for u in np.arange(1, m + 1) / m]
    last = P[-1]; g = V(0, 0, -2.5); d = unit((g - last) * [1, 0, 1]); T = top + 3; rr = 4.6 * bulk; at = lambda b, y: V(g[0] - d[0] * b, y, g[2] - d[2] * b); a1 = a0 + SP + CL
    P += [on(a1 + 0.42, rnd * 0.98, top + 5.0), on(a1 + 0.86, rnd * 0.80, top + 6.4)]; e = P[-1]; d = unit((g - e) * [1, 0, 1]); w = V(-d[2], 0, d[0]); P += [at(3.4, T + 4.4), at(0.6, T - 2), at(0, T - 10), at(0, 4), at(0, -8), at(0, -22), at(0, -38), at(0, -54), at(0, -74), at(0, -90)]
    return dict(name="azure_flight", size=size, joints=40, seg=9.0, path=P, line=2.2, speed=lambda s, y, S: None, under=foot, ground=g, a=(1.7, 19.0), lash=1.7)
def serpent():
    """Middle: where the wielder stands, on the ground."""
    size, R_, Q = 2.6, 8.0, 6.3; a0 = math.pi / 2 + 0.9; mid, E = V(0, 0, 12), V(0, 9.8, 21); on = lambda a, q, y, c=mid: c + V(-math.cos(a) * q, y, math.sin(a) * q); st = on(a0 - 0.5, R_, 0)
    P = [st + V(0, y, 0) for y in (-56, -44, -32, -20, -10)] + [on(a0 - 0.35, R_, -2.5)] + [on(a0 + 4.75 * i / 10, R_, 1.1 + 1.4 * math.sin(i / 10 * math.pi)) for i in range(11)]; sd = 1
    ring = lambda a, q: V(E[0] + math.sin(a) * Q, E[1] - math.cos(a) * Q, E[2] + q); P += [ring(sd * (0.12 + i * 0.42), 1.9 - 0.115 * min(i, 20)) for i in range(23)]; cut = len(P); H = P[-1]; c = mid; a1 = math.atan2(H[2] - c[2], -(H[0] - c[0]))
    # out of the ring at its top, going the way it was going; wide round what it has made, climbing; then over in one arch and straight down through the middle
    P += [on(a1 - 0.5, 8.6, 13.6), on(a1 - 1.0, 8.2, 9.6), on(a1 - 1.6, 7.8, 5.6)] + [on(a1 - (2.2 + 4.6 * u), 7.4 + 1.4 * u, 3.2 + 6.2 * u * u) for u in np.arange(8) / 7]; z = a1 - 6.8
    P += [on(z - 0.36, 9.0, 12.2)] + [on(z - 0.52, 4.5 + 4.5 * math.cos(t), 14.8 + 4.6 * math.sin(t)) for t in np.linspace(0, math.pi, 7)] + [on(z, 0, y) for y in (11, 6, 2)] + [on(z, 0, -5 * i) for i in range(1, 15)]
    return dict(name="serpent_flight", size=size, joints=36, seg=8.0, path=P, line=1.9, ground=c, under=st, a=(0.85, 11.0), lash=0.0, cut=cut)
GATE = V(-15.6, 6.6, 16.2)                                            # (the crack it comes out of)
def black():
    """Middle: where the wielder stands, (heukryong.js). Out of a crack in the wall of its space (heukryong.js sets it there), before them and to the left; across before their eyes, round to the right and in behind
    them, where it hangs over their head and looks on; then over them, through the line that stands before them (tools/domain3d.py black_way, 15.5 blocks off), into the dark behind it, and down."""
    on = lambda a, q, y: V(-math.cos(a) * q, y, math.sin(a) * q); C = GATE; o_ = unit(V(C[0], 0, C[2])); st = C
    P = [C + o_ * d for d in (66, 54, 42, 31, 20, 9)] + [C - o_ * 2, V(-10.8, 6.0, 12.6), V(-5.6, 5.3, 11.0)] + [on(a_, 9.8, 5.0 + 1.3 * u ** 1.3) for u, a_ in zip(np.arange(6) / 5, np.linspace(1.42, math.pi + 0.05, 6))]
    P += [V(10.2, 6.7, -4.2), V(9.4, 7.0, -8.2), V(6.8, 7.5, -11.6), V(3.2, 8.1, -13.4), V(0.4, 8.5, -12.0), V(-0.3, 8.8, -9.0), V(0, 8.9, -5.6), V(0.1, 8.9, -2.4), V(0, 8.4, 1.6), V(0, 7.8, 7.0), V(0, 7.2, 13.0), V(0, 9.4, 19.0), V(0, 9.8, 25.0), V(0, 6.6, 30.4), V(0, 0, 33.2)] + [V(0, -7 * i, 34.2) for i in range(1, 11)]
    return dict(name="black_flight", size=1.7, joints=40, seg=9.0, path=P, line=1.5, ground=V(0, 0, 4), under=st, gate=C, a=(0.7, 17.0), lash=1.0)
FLIGHTS = {"azure": azure, "serpent": serpent, "black": black}

def solve(which, fps=30):
    F = FLIGHTS[which](); step = 0.1; base = soft(spline(F["path"], step), F["line"], step); base = even(base, step); n = len(base); S = np.arange(n) * step; seg = F["seg"] * F["size"] / 16; L = F["joints"] * seg
    # where it comes up out of the ground, where it goes in, for good
    above = np.nonzero(base[:, 1] > 0)[0]; s_up, s_in = S[above[0]], S[above[-1]]; s_up = S[np.linalg.norm(base - F["gate"], axis=1).argmin()] if "gate" in F else s_up
    # it swims: its way swings from side to side and, slower, up and down; not where it stands on end, nor as it goes in
    tan = np.gradient(base, step, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; flat = np.clip(1.15 - 1.25 * np.abs(tan[:, 1]) ** 2, 0, 1); flat = np.convolve(np.pad(flat, 30, "edge"), np.ones(61) / 61, "valid") * ss((S - s_up) / 14) * (1 - ss((S - s_in + 34) / 14)); A, lam = F["a"]
    if which == "serpent": near = np.linalg.norm(base - V(0, 9.8, 21), axis=1) < 8.6; flat = flat * (1 - np.convolve(np.pad(near.astype(float), 50, "edge"), np.ones(101) / 101, "valid")) * (1 - np.clip(base[:, 1] / 9, 0, 1))      # (on the ground it goes as a snake goes; in the air, as it is carried)
    if which != "serpent": flat = np.convolve(np.pad(np.clip(1.15 - 1.25 * np.abs(tan[:, 1]) ** 2, 0.5, 1), 60, "edge"), np.ones(121) / 121, "valid") * ss((S - s_up + 14) / 12) * (1 + 0.05 * ss((S - s_in + 40) / 26))      # (it swims all the way, up and down too, though less)
    hz = np.cross(tan, V(0, 1, 0)); side = carried(tan, hz, 0.05 * np.clip(1 - (np.abs(tan[:, 1]) / 0.85) ** 4, 0, 1), int(np.nonzero((np.abs(tan[:, 1]) < 0.5) & (S > s_up))[0][0])); nrm_ = np.cross(side, tan); sw = A * flat * np.sin(S * TAU / lam); rise = 0.5 * A * flat * np.sin(S * TAU / (lam * 0.83) + 1)
    if which == "azure": k_ = (S > s_up + 25) & (S < s_in - 50); low = S[k_][base[k_, 1].argmin()]; sw = sw * (1 - 0.32 * np.exp(-((S - low) / 11) ** 2)); rise = rise * (1 - 0.9 * np.exp(-((S - low - 9) / 15) ** 4))      # (low and fast it holds itself steadier, and the climb out is one sweep)
    if which == "black": sw = sw * (1 - 0.88 * np.exp(-(np.linalg.norm(base - V(0.1, 8.9, -6.5), axis=1) / 7.5) ** 4) * (S > s_up + 30))      # (drawn back, it goes straight back, not aside)
    way = soft(base + side * sw[:, None] + nrm_ * rise[:, None], 0.8, step); m = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]); q = np.arange(0, m[-1], step); way = np.stack([np.interp(q, m, way[:, k]) for k in range(3)], 1); n = len(way); S = np.arange(n) * step
    above = np.nonzero(way[:, 1] > 0)[0]; s_up, s_in = S[above[0]], S[above[-1]]; s_up = S[np.linalg.norm(way - F["gate"], axis=1).argmin()] if "gate" in F else s_up; tan = np.gradient(way, step, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; at = lambda s: np.array([np.interp(s, S, way[:, k]) for k in range(3)])
    # how fast (blocks a second), told along the way; then the clock
    if which == "azure":
        y_ = np.convolve(np.pad(way[:, 1], 50, "edge"), np.ones(101) / 101, "valid"); v = np.sqrt(np.clip(740 - 24 * (np.maximum(y_, 0) - 4), 185, 760)) * (1 + 0.62 * ss((S - s_in + 30) / 30)) + 1.2 * np.sin(S * 2 * TAU / lam)      # (what it gains going down it spends going up: a heavy thing; a stroke to either side, and a surge with each; and it throws itself into the dive)
        v = np.convolve(np.pad(v, 60, "edge"), np.ones(121) / 121, "valid"); t_ = np.concatenate([[0], np.cumsum(step / ((v[1:] + v[:-1]) / 2))]); s0 = s_up - 1.0; t_ -= np.interp(s0, S, t_); LIFE = float(np.interp(s_in + L + 3, S, t_)); T = np.arange(0, LIFE + 1e-6, 1 / fps); s = np.interp(T, t_, S)
    elif which == "black":                                           # (heukryong.js keeps the time: it begins at tick 8; it hangs behind them from 60 to 102, and is through the line at 120)
        tk = lambda k: (k - 8) / 20; back = np.nonzero((S > s_up + 40) & (way[:, 2] > -6.3) & (np.abs(way[:, 0]) < 2.5))[0]; h0 = S[back[0]]; wall = S[np.nonzero((S > h0) & (way[:, 2] > 14.6))[0][0]]
        s = curve([(0, s_up - 8), (0.42, s_up - 0.5), (0.90, s_up + (h0 - s_up) * 0.20), (1.30, s_up + (h0 - s_up) * 0.435), (1.75, s_up + (h0 - s_up) * 0.70), (2.20, s_up + (h0 - s_up) * 0.86), (tk(63), h0 - 0.4), (tk(76), h0 + 0.6), (tk(89), h0 + 0.9), (tk(99), h0 + 0.8), *[(tk(99 + 21.6 * a_), h0 + 0.8 + (wall - h0) * y_) for a_, y_ in ((0.2, 0.040), (0.4, 0.165), (0.6, 0.358), (0.8, 0.622), (1.0, 1.0))], (tk(121.8), wall + 2.4), (tk(125), wall + 5.0), (tk(129), wall + 10.2), (tk(135), wall + 15.8), (tk(143), max(s_in + 1, wall + 26)), (tk(150), s_in + 14), (tk(168), s_in + L + 5)], np.arange(0, tk(167), 1 / fps), 0.06); t0_ = np.arange(len(s)) / fps; s = s + 0.62 * np.sin(t0_ * TAU * 1.25) * ss(t0_ / 0.5) * (1 - ss((t0_ - 1.9) / 0.6)); T = np.arange(len(s)) / fps; LIFE = float(T[-1])
    else:                                                            # (the eye keeps the time: hyeonmu.js OPENS 60, SHUTS 122, BREAKS 176 ticks; it begins at tick 3)
        E_ = V(0, 9.8, 21); inring = np.nonzero(np.linalg.norm(way - E_, axis=1) < 6.9)[0]; r0 = S[inring[0]]; r1 = r0 + TAU * 6.3 * 1.20; r2 = r1 + 12.0; tk = lambda k: (k - 3) / 20
        s = curve([(0, s_up - 1), (tk(34), r0), (tk(58), r1 - 0.8), (tk(68), r1), (tk(118), r2), (tk(130), r2 + 6.5), (tk(160), s_in - 19.8), (tk(168), s_in - 15.6), (tk(176), s_in + 0.5), (tk(182), s_in + 16), (tk(208), s_in + 68)], np.arange(0, tk(200), 1 / fps), 0.12); T = np.arange(len(s)) / fps; LIFE = float(T[-1])
    # which way its back is: up, leaning into the turn; carried along unturned where it stands on end
    curv = np.gradient(tan, step, axis=0); vs = np.gradient(s, 1 / fps); vv = np.interp(S, s, vs); hw = 75 if which != "serpent" else 20; k_ = np.hanning(2 * hw + 3)[1:-1] if which != "serpent" else np.ones(41); k_ = k_ / k_.sum(); curv = np.stack([np.convolve(np.pad(curv[:, c], hw, "edge"), k_, "valid") for c in range(3)], 1)      # (it banks to the turn it is making, not to every stroke)
    lean = curv * (np.minimum(vv, 26) ** 2)[:, None] / 60.0 * (0.55 if which != "serpent" else 0.2); pref = V(0, 1, 0) + lean; ringed = np.zeros(n)
    if which == "serpent":                                          # (wound into the ring it has its back to the wielder, its belly away from them)
        ringed = (np.abs(np.linalg.norm(way - V(0, 9.8, 21), axis=1) - 6.2) < 1.6) & (np.abs(way[:, 2] - 21.7) < 2.4); ringed = np.convolve(np.pad(ringed.astype(float), 70, "edge"), np.ones(141) / 141, "valid"); pref = pref * (1 - ringed)[:, None] + V(0, 0, -1) * ringed[:, None]
        o = way - V(0, 0, 12); o[:, 1] = 0; o /= np.maximum(np.linalg.norm(o, axis=1), 0.5)[:, None]; m_ = ((S > s_in - 48) & (tan[:, 1] > 0.1)).astype(float); m_ = np.convolve(np.pad(m_, 40, "edge"), np.ones(81) / 81, "valid"); pref = pref + o * (1.6 * m_)[:, None]; ringed = np.maximum(ringed, 0.7 * m_)      # (climbing, its back is outward: so it need not roll as it comes over)
    up = np.zeros((n, 3)); good = np.abs(tan[:, 1]) < 0.8
    start = int(np.nonzero(good & (S > s_up))[0][0]); proj = lambda v_, i: unit(v_ - tan[i] * (v_ @ tan[i]))
    up[start] = proj(pref[start], start)
    for rng in (range(start + 1, n), range(start - 1, -1, -1)):
        p = up[start]
        for i in rng: p = proj(p, i); w = (0.018 if which != "serpent" else 0.022) * max(ringed[i], 0, 1 - (abs(tan[i, 1]) / 0.92) ** 4); p = unit(p + (proj(pref[i], i) - p) * w) if w > 0 else p; up[i] = p
    up = soft(up, 0.6, step)
    G = dict(F=F, T=T, s=s, S=S, way=way, up=up, tan=tan, L=L, seg=seg, s_up=s_up, s_in=s_in, at=at, LIFE=LIFE, flat=flat, lam=lam); return pose(G, which)

def hang(t):
    """The Black Dragon behind its wielder -> how far its head is let down; how far drawn back for the blow."""
    return float(ss((t - 2.05) / 0.9) * (1 - ss((t - 4.05) / 0.5))), float(ss((t - 3.86) / 0.52) * (1 - ss((t - 4.52) / 0.5)))
def toward(A, B, w):
    """The turn A, brought by `w` toward B."""
    if w <= 0: return A
    M = A * (1 - w) + B * w; U_, _, Vt = np.linalg.svd(M); return U_ @ Vt
def leant(H, u, k=0.75):
    """H, its crown leaning some of the way the neck does."""
    d = H[:, 2]; v = H[:, 1] * (1 - k) + u * k; v = unit(v - d * (v @ d)); return np.stack([np.cross(v, d), v, d], 1)
def glance(t):
    """Where it looks: to one side, held, and to the other (-1..1)."""
    return math.tanh(1.1 * math.sin(TAU * (t - 2.75) / 1.9)) / math.tanh(1.1) + 0.12 * math.sin(4.3 * t)
def carried(tan, pref, w, i0):
    """A direction carried along the way without turning about it, drawn (by `w`) towards the one that is wanted."""
    n = len(tan); o = np.zeros((n, 3)); proj = lambda v_, i: unit(v_ - tan[i] * (v_ @ tan[i])); o[i0] = proj(pref[i0], i0)
    for rng in (range(i0 + 1, n), range(i0 - 1, -1, -1)):
        p = o[i0]
        for i in rng: p = proj(p, i); p = unit(p + (proj(pref[i], i) - p) * w[i]) if w[i] > 1e-6 else p; o[i] = p
    return o
def pose(G, which):
    """Every joint, at every moment: walked back from the head along the way, each link exactly its length."""
    F, T, s, S, way, up, L, seg = (G[k] for k in ("F", "T", "s", "S", "way", "up", "L", "seg")); J = F["joints"]; n = len(T); X = np.zeros((n, J + 1, 3)); U = np.zeros((n, J, 3)); lam = L * 0.62; beat = np.cumsum(np.gradient(s, T[1])) * T[1]
    fl = np.interp(S, np.arange(len(G["flat"])) * 0.1, G["flat"]); look = lambda q, A: np.stack([np.interp(q, S, A[:, k], left=None) for k in range(3)], -1)
    for i in range(n):
        wind = hang(T[i])[1] if which == "black" else 0; rec = want = 0.0
        for go in range(6 if wind > 1e-3 else 1):                    # (drawing back: first as it would lie; then with its neck bent, and its head brought back by just what the bend takes up, so that the rest of it lies where it lay)
            bk = wind if go else 0.0
            q = s[i] - np.linspace(0, L * 1.03, J * 6 + 1); u = np.linspace(0, 1.03, len(q)); q = q - rec * np.clip(1 - u / 0.5, 0, 1) ** 2; c = look(np.maximum(q, 0), way); c[q < 0] += V(0, 1, 0) * q[q < 0][:, None]; h = look(np.maximum(q, 0), up); a = (1 + (0.9 * ss((T[i] - 0.45) / 0.4) * (1 - ss((T[i] - 1.5) / 0.7)) if which == "black" else 0)) * F["lash"] * F["size"] * 0.95 * np.clip(u, 0, 1) ** 1.5 * np.interp(np.maximum(q, 0), S, fl)      # (the lash of it: a wave running down the body, wider the further back)
            if F["lash"]: t = np.gradient(c, axis=0); sd = np.cross(t, h); sd /= np.linalg.norm(sd, axis=1)[:, None]; c = c + sd * (a * np.sin(u * L * TAU / lam - beat[i] * 0.42 * TAU / lam * 1.0 - 1.4 * T[i]))[:, None]
            if which == "black": w = float(ss((T[i] - 1.9) / 0.9) * (1 - ss((T[i] - 4.5) / 0.8))) * ss(u / 0.14); c = c + sd * (0.55 * w * np.sin(u * TAU * 1.25 - 1.9 * T[i]))[:, None] + h * (0.42 * w * np.sin(u * TAU * 0.9 - 1.5 * T[i] + 1))[:, None]      # (it hangs there, but it does not stand: breath goes down the length of it)
            if which == "black":                                       # (its neck: let down from the shoulders to look at them, going after the look; then drawn up and back before it throws itself)
                t_ = T[i]; dn = hang(t_)[0]; c = c + h * (0.36 * np.exp(-((u * L - 38 * (t_ - 5.60)) / 5.0) ** 2) * ss((t_ - 5.58) / 0.22) * (1 - ss((u - 0.75) / 0.25)))[:, None] if t_ > 5.58 else c      # (the shock of it runs down it)
                nk = np.clip(1 - u / 0.17, 0, 1) ** 2; ws = np.clip(u / 0.52, 0, 1); c = c + (h * (-1.9 * dn + 0.2 * bk) + sd * (0.35 * dn * glance(t_ - 0.15))) * nk[:, None] + (h * -2.6) * (bk * np.sin(TAU * ws) * np.sin(math.pi * ws) ** 0.6)[:, None]      # (drawn back, only its neck goes: what it gives up in length it lays in a bend; the rest of it holds)
                c = c - V(0, 3.4, 0) * (ss((t_ - 3.7) / 1.3) * (1 - ss((t_ - 5.75) / 0.6)) * ss((u - 0.58) / 0.36))[:, None]                      # (and its tail sinks out of the way its head will take)
            elif not F["lash"]:                                         # (wound up, it breathes and shifts its coils; and coming down it is a live thing, not a pole)
                E_ = V(0, 9.8, 21); m = ss((9.0 - np.linalg.norm(c - E_, axis=1)) / 2.5); m = m * ss((T[i] - 1.9) / 1.2) * (1 - ss((T[i] - 4.9) / 1.9)); nk = m * (1 - ss(u / 0.17)); c = c + (c - E_) * (0.045 * m * math.sin(2.1 * T[i]) - 0.10 * nk * (1 + math.sin(2.0 * T[i])))[:, None] + V(0, 0, 1) * (0.34 * m * np.sin(u * TAU * 1.6 - 1.7 * T[i]) - 1.1 * nk * (1 + 0.6 * math.sin(1.7 * T[i] + 1)))[:, None]      # (its neck stands off the ring toward them, and sways)
                w = ss((q - (G["s_in"] - 24)) / 10) * ss((c[:, 1] + 8) / 7) * ss(u / 0.12); t = np.gradient(c, axis=0); sd = np.cross(t, h); sd /= np.linalg.norm(sd, axis=1)[:, None]; c = c + sd * (0.55 * w * np.sin(u * TAU * 1.7 - 5.5 * T[i]))[:, None]
            far = np.linalg.norm(np.diff(c[u <= 0.54], axis=0), axis=1).sum(); want = far if not go else want; rec = max(0.0, rec + far - want)
        X[i, 0] = c[0]; j = 0
        for k in range(1, J + 1):                                       # (the next joint: the first place down the line a link's length from this one)
            p = X[i, k - 1]
            while j + 1 < len(c) - 1 and np.linalg.norm(c[j + 1] - p) < seg: j += 1
            A, B = c[j] - p, c[min(j + 1, len(c) - 1)] - p; d = B - A; aa, bb, cc = d @ d, 2 * A @ d, A @ A - seg * seg; w = (-bb + math.sqrt(max(0, bb * bb - 4 * aa * cc))) / (2 * aa + 1e-12); X[i, k] = p + unit(A + d * max(0, w)) * seg
            U[i, k - 1] = h[min(len(h) - 1, j)]
    if which == "black": k_ = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); k_ /= k_.sum(); X = np.stack([np.stack([np.convolve(np.pad(X[:, j, c], 4, "edge"), k_, "valid") for c in range(3)], 1) for j in range(J + 1)], 1)      # (no joint slips from one frame to the next)
    G.update(X=X, U=U); return G

def paddle(rot, G, which, lg, sd, T, part):
    """Hanging in the air it treads it, slowly, each foot in its turn, the claws opening and closing; and its legs gather as it draws back."""
    if which != "black": return
    k = {"FL": 0, "HR": 1, "FR": 2, "HL": 3}[lg + sd]; late = {"leg": 0, "shin": 0.8, "foot": 1.5}[part]; w = ss((T - 2.2) / 0.7) * (1 - ss((T - 4.7) / 0.4)); g = ss((T - 4.1) / 0.5) * (1 - ss((T - 4.8) / 0.4))
    rot[f"{part}{lg}{sd}"][:, 0] += w * {"leg": 10, "shin": 9, "foot": 13}[part] * np.sin(TAU * T / 1.7 + k * TAU / 4 - late) + g * {"leg": 16, "shin": -20, "foot": 18}[part]; part == "leg" and rot[f"leg{lg}{sd}"].__setitem__((slice(None), 2), rot[f"leg{lg}{sd}"][:, 2] + (1 if sd == "L" else -1) * w * 4 * np.sin(TAU * T / 1.7 + k * TAU / 4))
def tracks(G, which):
    """-> the angles of its bones (the file's), where its head is, how wide its jaws are."""
    F, T, X, U = G["F"], G["T"], G["X"], G["U"]; J, n = F["joints"], len(T); az = which != "serpent"; k = 16 / F["size"]; Z0 = 4.0 if az else 0.0; name = "body" if az else "link"; rot = {}; put = lambda b, i, M: rot.setdefault(b, np.zeros((n, 3))).__setitem__(i, angles(M)); yaw = np.zeros(n)
    seen = lambda v: V(v[0], v[1], -v[2])                                # (as it is seen: right, up, and away is -z)
    Y = 0.0; FR = []
    for i in range(n):
        fr = []
        for j in range(J): d = unit(seen(X[i, j + 1] - X[i, j])); u = seen(U[i, j]); u = unit(u - d * (u @ d)); fr.append(np.stack([np.cross(u, d), u, d], 1))
        FR.append(fr); f = -fr[0][:, 2]; a = math.degrees(math.atan2(f[0], -f[2])) if math.hypot(f[0], f[2]) > 0.05 else Y      # (the turn of the whole: where its head is going, on the level; standing on end, where its back says)
        b_ = fr[0][:, 1] * (-1 if f[1] > 0 else 1); a2 = math.degrees(math.atan2(b_[0], -b_[2])); w = float(ss((abs(f[1]) - 0.70) / 0.25)); near = lambda p, q: q + (p - q + 180) % 360 - 180; a2 = near(a2, a); a = near(a * (1 - w) + a2 * w, Y); Y = a; yaw[i] = Y
    k_ = np.exp(-0.5 * (np.arange(-24, 25) / 7.0) ** 2); yaw = np.convolve(np.pad(yaw, 24, "edge"), k_ / k_.sum(), "valid")      # (it need not be exact, only even: what it leaves over, the neck takes)
    for i in range(n):
        fr = FR[i]; Ry = R(0, yaw[i], 0); put("body0" if az else "link0", i, Ry.T @ fr[0])
        if which == "black": w_, b_ = hang(T[i] - 0.08)      # (the neck leads, the head settles after it)
        # the head goes before: it is already looking where the neck will be
        s = G["s"][i]; a_ = G["at"](s + (3.6 if az else 1.5)) - G["at"](s + 0.2); d = unit(-seen(a_)); d = unit(d * 0.6 + fr[0][:, 2] * 0.4); u = fr[0][:, 1]; u = unit(u - d * (u @ d)); H = np.stack([np.cross(u, d), u, d], 1); q_ = 0 if az else float(ss((T[i] - 2.4) / 0.8) * (1 - ss((T[i] - 4.9) / 1.7))); H = H @ R(7 * q_ * math.sin(1.9 * T[i]), 15 * q_ * math.sin(2.3 * T[i] + 0.6), 0) if q_ else H; H = toward(H, leant(R(0, 14 * w_ * glance(T[i]), 0) @ R((31 + 3 * math.sin(1.5 * T[i])) * w_ - 7 * b_, 0, 5 * w_ * glance(T[i] - 0.1)), fr[0][:, 1]), min(1.0, w_ + b_ + float(ss((T[i] - 4.5) / 0.3) * (1 - ss((T[i] - 5.2) / 0.35))))) if which == "black" else H; put("head", i, (Ry.T if az else fr[0].T) @ H)
        for j in range(1, J): put(f"{name}{j}", i, fr[j - 1].T @ fr[j])
    if which == "black":                                            # (its head is heavy: it comes to where it looks, it does not snap there)
        W = np.stack([R(0, yaw[i], 0) @ R(*rot["head"][i]) for i in range(n)]); g = np.exp(-0.5 * (np.arange(-10, 11) / 3.2) ** 2); g /= g.sum(); W = np.pad(W, ((10, 10), (0, 0), (0, 0)), "edge")
        for i in range(n): U_, _, Vt = np.linalg.svd(np.einsum("k,kij->ij", g, W[i:i + 21])); put("head", i, R(0, yaw[i], 0).T @ U_ @ Vt)
    if az:                                                          # the legs trail the harder it flies, and row, a stroke to each swing of the body; the rest of it (mane, beard, crests, whiskers) streams as it always has
        v = np.gradient(G["s"], T[1]); v_ = np.convolve(np.pad(v, 12, "edge"), np.hanning(27)[1:-1] / np.hanning(27).sum(), "valid"); dive = float(np.interp(G["s_in"], G["s"], T)) - 0.95; ph = G["s"] * TAU / G["lam"]; Z = 0 * T
        for lg, back in (("F", 6.0), ("H", 21.0)):
            for sg, sd in ((1, "L"), (-1, "R")): w = ph - back * G["seg"] * TAU / G["lam"] + (0 if sg > 0 else math.pi); fold = ss((T - dive - (0.12 if lg == "H" else 0) - (0.05 if sg > 0 else 0)) / 0.6); sweep = np.clip((v_ - 15) * 2.0, -6, 26) + 62 * fold; row = np.sin(w) * (1 - 0.75 * fold); rot[f"leg{lg}{sd}"] = np.stack([sweep * 0.7 + 17 * row, Z, sg * ((5 + 5 * row) * (1 - fold) + 24 * fold)], 1); paddle(rot, G, which, lg, sd, T, "leg"); rot[f"shin{lg}{sd}"] = np.stack([sweep * 0.35 + 15 * np.sin(w - 0.9) * (1 - 0.6 * fold), Z, Z], 1); paddle(rot, G, which, lg, sd, T, "shin"); rot[f"foot{lg}{sd}"] = np.stack([sweep * 0.5 + 14 * fold + 18 * np.sin(w - 1.6) * (1 - 0.6 * fold), Z, Z], 1); paddle(rot, G, which, lg, sd, T, "foot")
    pos = np.array([seen(p) for p in X[:, 0]]) * k - V(0, 0, Z0); G.update(yaw=yaw, pos=pos, rot=rot); return rot, pos, yaw

def jaws(G, which):
    T = G["T"]; t = lambda s: float(np.interp(s, G["s"], T)); up, inn = t(G["s_up"]), t(G["s_in"])
    if which == "black": return curve([(0, 24), (0.8, 12), (2.3, 6), (3.3, 13), (4.0, 7), (4.55, 10), (4.85, 40), (5.7, 43), (6.4, 16), (G["LIFE"], 10)], T, 0.08)
    if which != "serpent": return curve([(0, 26), (up + 0.5, 34), (up + 1.6, 12), (inn * 0.52, 9), (inn * 0.56, 30), (inn * 0.66, 11), (inn - 1.5, 14), (inn - 0.9, 40), (inn, 42), (G["LIFE"], 20)], T, 0.12)
    return curve([(0, 24), (1.0, 10), (2.0, 7), (5.0, 8), (6.3, 14), (8.1, 34), (8.6, 40), (G["LIFE"], 30)], T, 0.08)

def animation(which):
    G = solve(which); rot, pos, yaw = tracks(G, which); T = G["T"]; az = which != "serpent"; B = bones(which); rest = {n: np.array(b["rot"], float) for n, b in B.items()}; out = {n: unwrap(v) - rest.get(n, 0) for n, v in rot.items()}; out["fly_turn"] = np.stack([0 * yaw, yaw, 0 * yaw], 1); jaw = jaws(G, which)
    A = bake(T, out, {"fly": pos}, tol=0.05); A["jaw"] = bake(T, {"jaw": np.stack([jaw + 1.5 * np.sin(T * 5), 0 * T, 0 * T], 1)}, tol=0.2)["jaw"]; top = "dragon" if az else "fly_root"; A[top] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}
    if az:
        import dragon3d as D
        for n_, b_ in list(D.animation()["animations"].values())[0]["bones"].items():
            if n_ not in A and not n_.startswith("body"): A[n_] = b_
    return {"format_version": "1.8.0", "animations": {f"animation.bw.{G['F']['name']}.live": {"animation_length": round(float(T[-1]), 3), "loop": "hold_on_last_frame", "bones": A}}}, G

def bones(which):
    if which == "black":
        import black3d, dragon3d as D
        if not D.BONES: D.build()
        return D.BONES
    if which != "serpent":
        import azure3d, dragon3d as D
        if D.NAME != "azure_dragon" or not D.BONES: D.build()
        return D.BONES
    import dragon3d as D
    if "link0" not in D.BONES:
        import spectacle3d as SP
        bones.tex = SP.build("black_serpent")[0]
    return D.BONES
def geometry(geo, which):
    """The model's own file, with three joints more for the flight to hang on."""
    az = which != "serpent"; g = json.loads(json.dumps(geo)); m = g["minecraft:geometry"][0]; L = m["bones"]; P = [0, 0, 4.0 if az else 0.0]; new = [{"name": "fly", "pivot": P, "parent": "dragon" if az else "fly_root"}, {"name": "fly_turn", "pivot": P, "parent": "fly"}]
    if not az: new.insert(0, {"name": "fly_root", "pivot": [0, 0, 0]})
    for b in L:
        if b["name"] in (("head", "body0") if az else ("link0",)): b["parent"] = "fly_turn"
    m["bones"] = L[:1] + new + L[1:] if az else new + L; m["description"]["identifier"] = f"geometry.bw.{FLIGHTS[which]()['name']}"; return g

def figures(G, which):
    T, X, s = G["T"], G["X"], G["s"]; dt = T[1]; print(f"{which}: {G['LIFE']:.2f} s; out at {np.interp(G['s_up'], s, T):.2f}, in at {np.interp(G['s_in'], s, T):.2f}; way {G['s_in'] - G['s_up']:.0f} blocks; body {G['L']:.1f}")
    v = np.diff(X, axis=0) / dt; a = np.diff(v, axis=0) / dt; j = np.linalg.norm(np.diff(a, axis=0), axis=2) / dt; sp = np.linalg.norm(v, axis=2); print("  speed: head %.1f..%.1f, tail to %.1f blocks/s;  change of speed at most %.0f blocks/s2;  jerk %.0f" % (sp[:, 0].min(), sp[:, 0].max(), sp[:, -1].max(), np.linalg.norm(a, axis=2).max(), j.max()))
    W = sorted(((np.linalg.norm(turned(v_), axis=1).max() / dt, np.linalg.norm(np.diff(turned(v_), axis=0), axis=1).max() / dt / dt, np.abs(np.diff(unwrap(v_), axis=0)).max(), n) for n, v_ in G["rot"].items()), reverse=True)[:5]; print("  joints: " + "; ".join("%s %.0f deg/s, %.0f deg/s2, %.1f a frame" % (n, w, a_, e) for w, a_, e, n in W)); bend = max(np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", (X[:, k + 1] - X[:, k]) / G["seg"], (X[:, k] - X[:, k - 1]) / G["seg"]), -1, 1))).max() for k in range(1, X.shape[1] - 1)); print(f"  sharpest bend at a joint {bend:.0f} deg; head turns whole at most {np.abs(np.diff(G['yaw'])).max():.1f} deg a frame")

def data():
    o = {}
    for w in FLIGHTS:
        G = solve(w); t = np.arange(0, G["LIFE"], 0.05); p = np.stack([np.interp(t, G["T"], G["X"][:, 0, k]) for k in range(3)], 1); H = lambda s: round(float(np.interp(s, G["s"], G["T"])) * 20); o[w] = {"size": G["F"]["size"], "up": H(G["s_up"]), "hit": H(G["s_in"]), "ticks": len(t), "life": round(G["LIFE"] + 0.1, 2), "long": round(G["L"], 2), "head": [round(float(v), 2) for q in p for v in q]}
    open(os.path.join(HERE, "..", "BP", "scripts", "flights.js"), "w").write("// Generated by tools/flightmove.py: the great flights - where the head is at every tick (x to the wielder's right, y up, z the way they face; blocks, at full size).\nexport const FLIGHTS = " + json.dumps(o, separators=(",", ":")) + ";\n"); return o

def film(which, path, k=24, cam=None):
    from PIL import Image
    from multiprocessing import Pool
    global _S, _C; _C = cam; G = solve(which); rot, pos, yaw = tracks(G, which); figures(G, which); import dragon3d as D; B = bones(which); tex = D.build()[0] if which != "serpent" else bones.tex; T = G["T"]; _S = (which, G, rot, pos, yaw, tex); tt = np.linspace(*((0.1, min(T[-1], np.interp(G["s_in"], G["s"], T) + 0.8)) if not cam else cam[:2]), k)
    with Pool() as p: ims = p.map(_shot, tt)
    c = 6; w, h = ims[0].size; o = Image.new("RGB", (c * w, -(-k // c) * h)); [o.paste(m, (i % c * w, i // c * h)) for i, m in enumerate(ims)]; o.save(path)
def verts(which, rot, i, pos, yaw, size):
    import dragon3d as D
    B = D.BONES; p = {n: tuple(np.array(v[i]) - np.array(B[n]["rot"])) for n, v in rot.items() if n in B}; VV, U, Q = D.posed(p); P = V(0, 0, 4.0 if which != "serpent" else 0.0); VV = (VV - P) @ R(0, yaw[i], 0).T + P + pos[i]; return VV * size / 16, U, Q
def _shot(t):
    from PIL import ImageDraw
    import dragon3d as D
    which, G, rot, pos, yaw, tex = _S; i = min(len(G["T"]) - 1, int(round(t / G["T"][1]))); VV, U, Q = verts(which, rot, i, pos, yaw, G["F"]["size"]); keep = (VV[Q][:, :, 1].max(1) > 0); Q = Q[keep] if keep.any() else Q[:1]; n0 = len(VV); g = []; gq = []; mid = G["F"]["ground"]
    for a in range(-20, 21, 4):
        for b in range(-20, 21, 4): k = n0 + len(g); x, z = mid[0] + a, -(mid[2] + b); g += [[x - .3, 0, z - .3], [x + .3, 0, z - .3], [x + .3, 0, z + .3], [x - .3, 0, z + .3]]; gq.append([k, k + 1, k + 2, k + 3])
    VV = np.concatenate([VV, np.array(g)]); U = np.concatenate([U, np.zeros((len(g), 2)) + U[Q[0][0]]]); Q = np.concatenate([Q, np.array(gq)]); m = D.render(VV, U, Q, tex, 0, 16, 9.0 if which != "serpent" else 12.5, (420, 380), np.array([mid[0], 10.0, -mid[2]]), ss=1) if not _C else D.render(VV, U, Q, tex, _C[2], _C[3], _C[4], (420, 380), VV[:n0].mean(0), ss=1); ImageDraw.Draw(m).text((6, 4), f"{t:.2f}", fill=(255, 230, 120)); return m
if __name__ == "__main__":
    if sys.argv[1] == "--data": print({k: {a: b for a, b in v.items() if a != "head"} for k, v in data().items()})
    elif len(sys.argv) > 2: film(sys.argv[1], sys.argv[2], int(sys.argv[8]) if len(sys.argv) > 8 else 24, [float(v) for v in sys.argv[3:8]] if len(sys.argv) > 7 else None)      # (... out.png t0 t1 yaw pitch scale frames: a camera that goes with it)
    else: G = solve(sys.argv[1]); tracks(G, sys.argv[1]); figures(G, sys.argv[1])
