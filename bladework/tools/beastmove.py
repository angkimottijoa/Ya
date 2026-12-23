"""How the great beasts move (신수의 움직임): whole performances, worked out joint by joint beforehand and laid down as one unbroken animation each, so that
nothing about them hangs on what the server says from tick to tick. This file holds what they share; the performances are in tigermove.py and flightmove.py.

  curve      a smooth line through (time, value) pairs: no corner in it, nor in its speed
  Rig        a model's bones, in the space it is seen in (tools/rig.py): where every joint is for a pose, and the pose that puts a joint where it is wanted
  bake       the pose at every thirtieth of a second -> a Bedrock animation, with what lies on the straight line between its neighbours left out
"""
import math
import numpy as np
from rig import _rot, flip

def curve(keys, T, soft=0.045):
    """keys: [(t, v)...], v a number or a tuple. Monotone cubic through them, then its corners rubbed off over `soft` seconds. T must be evenly spaced."""
    t = np.array([k[0] for k in keys], float); v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys]); h = np.diff(t)[:, None]; d = np.diff(v, axis=0) / h; m = np.zeros_like(v)
    if len(t) > 2:
        a, b = d[:-1], d[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = a * b > 0
        with np.errstate(divide="ignore", invalid="ignore"): m[1:-1] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
    dt = T[1] - T[0]; n = max(1, int(round(3 * soft / dt))); E = np.concatenate([T[0] - dt * np.arange(n, 0, -1), T, T[-1] + dt * np.arange(1, n + 1)]); x = np.clip(E, t[0], t[-1]); i = np.clip(np.searchsorted(t, x, "right") - 1, 0, len(t) - 2); s = ((x - t[i]) / h[i, 0])[:, None]; H = h[i]
    y = (2 * s ** 3 - 3 * s ** 2 + 1) * v[i] + (s ** 3 - 2 * s ** 2 + s) * H * m[i] + (3 * s ** 2 - 2 * s ** 3) * v[i + 1] + (s ** 3 - s ** 2) * H * m[i + 1]
    k = np.exp(-0.5 * (np.arange(-n, n + 1) * dt / soft) ** 2); k /= k.sum(); y = np.stack([np.convolve(y[:, c], k, "valid") for c in range(y.shape[1])], 1)
    return y[:, 0] if np.ndim(keys[0][1]) == 0 else y

ss = lambda x: (lambda q: q * q * q * (q * (6 * q - 15) + 10))(np.clip(x, 0, 1))
def R(rx=0, ry=0, rz=0): return _rot(rx, ry, rz)
def angles(M):
    """The three angles of a turning, as an animation file has them (rig._rot undone)."""
    return np.array([-math.degrees(math.atan2(M[2, 1], M[2, 2])), -math.degrees(math.asin(max(-1, min(1, -M[2, 0])))), math.degrees(math.atan2(M[1, 0], M[0, 0]))])
unit = lambda v: v / max(1e-9, np.linalg.norm(v))
def least(a, b):
    """The least turning that brings the way a to the way b."""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1e-6, 1 + c)
def basis(d, n): d = unit(d); n = unit(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)

class Rig:
    def __init__(s, BONES): s.P = {n: flip(b["pivot"]) for n, b in BONES.items()}; s.up = {n: b["parent"] for n, b in BONES.items()}; s.W = {}
    def root(s, n, r=np.eye(3), pos=(0, 0, 0), k=1.0): s.W[n] = (r * k, s.P[n] + np.asarray(pos, float)) if not s.up[n] else (s.W[s.up[n]][0] @ (r * k), s.at(s.up[n], s.P[n]) + s.W[s.up[n]][0] @ np.asarray(pos, float))
    def turn(s, n, r): s.root(n, r)
    def at(s, n, p): """Where the point p of the resting model is, carried by bone n."""; M, q = s.W[n]; return q + M @ (np.asarray(p, float) - s.P[n])
    def dirs(s, n): M = s.W[n][0]; return M / np.cbrt(np.linalg.det(M))
    def two(s, a, b, end, goal, k=1.0, knee=(0, 0, 1)):
        """Two bones (a, then b, whose far end rests at `end`) bent so that it comes to `goal`, its knee (or elbow) toward `knee`, as its parent sees it. Returns their turnings and by how much it falls short."""
        A0, B0, C0 = s.P[a], s.P[b], end; l1, l2 = np.linalg.norm(B0 - A0) * k, np.linalg.norm(C0 - B0) * k; pr = s.up[a]; A = s.at(pr, A0); N = s.dirs(pr); g = goal - A; L = np.linalg.norm(g); mx = 0.995 * (l1 + l2); lo = 0.93 * mx; far = L if L < lo else lo + (mx - lo) * (1 - math.exp(-(L - lo) / (mx - lo))); far = max(far, abs(l1 - l2) * 1.03); g = unit(g)
        n0 = unit(np.cross(B0 - A0, C0 - B0)); e = N @ unit(np.asarray(knee, float)); side = unit(e - g * (e @ g)); sg = 1 if (np.cross(unit(C0 - A0), n0) @ (B0 - A0)) > 0 else -1; n = sg * np.cross(side, g); c = (l1 * l1 + far * far - l2 * l2) / (2 * l1 * far); q = math.acos(max(-1, min(1, c)))
        B = A + g * (l1 * math.cos(q)) + side * (l1 * math.sin(q)); C = A + g * far
        Ra = basis(B - A, n) @ basis(B0 - A0, n0).T; Rb = basis(C - B, n) @ basis(C0 - B0, n0).T
        s.turn(a, N.T @ Ra); s.turn(b, Ra.T @ Rb); return N.T @ Ra, Ra.T @ Rb, abs(L - far)

def unwrap(a):
    """The same turnings told with no leap from one to the next: every turning has two tellings, and each of them any number of whole turns more."""
    a = np.array(a, float)
    for i in range(1, len(a)):
        q = a[i]; near = lambda v: a[i - 1] + (v - a[i - 1] + 180) % 360 - 180; u, w = near(q), near(np.array([q[0] + 180, 180 - q[1], q[2] + 180])); a[i] = u if np.abs(u - a[i - 1]).sum() <= np.abs(w - a[i - 1]).sum() else w
    return a
def turned(a):
    """How far (degrees) it really turns from each pose to the next, whatever the three angles say, and about which way: (n-1, 3)."""
    M = [_rot(*q) for q in a]; out = []
    for A, B in zip(M, M[1:]): D = A.T @ B; v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / 2; q = np.linalg.norm(v); out.append(v / max(q, 1e-9) * math.degrees(math.atan2(q, (np.trace(D) - 1) / 2)))
    return np.array(out)
def thin(T, V, tol):
    """The keys that are needed: the rest lie within `tol` of the straight line between those kept."""
    keep = {0, len(T) - 1}; st = [(0, len(T) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        u = ((T[a + 1:b] - T[a]) / (T[b] - T[a]))[:, None]; e = np.abs(V[a + 1:b] - (V[a] + (V[b] - V[a]) * u)).max(1); i = int(e.argmax())
        if e[i] > tol: keep.add(a + 1 + i); st += [(a, a + 1 + i), (a + 1 + i, b)]
    return sorted(keep)
def track(T, V, tol, nd=2):
    V = np.asarray(V, float); V = V[:, None] if V.ndim == 1 else V
    if np.ptp(V, axis=0).max() < tol: return [round(float(x), nd) for x in V[0]]
    return {f"{T[i]:.4f}": [round(float(x), nd) for x in V[i]] for i in thin(T, V, tol)}
def bake(T, rot, pos=None, scale=None, tol=0.12):
    """rot: bone -> (n, 3) angles; pos: bone -> (n, 3) in the seen space (x is turned over for the file); scale: bone -> (n, 3)."""
    B = {}
    for n, v in rot.items(): B.setdefault(n, {})["rotation"] = track(T, unwrap(v), tol)
    for n, v in (pos or {}).items(): B.setdefault(n, {})["position"] = track(T, np.asarray(v) * [-1, 1, 1], 0.03)
    for n, v in (scale or {}).items(): B.setdefault(n, {})["scale"] = track(T, v, 0.002, 4)
    return B
