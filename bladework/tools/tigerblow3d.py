"""The One Blow (일격; BP/scripts/tiger.js oneBlow): the White Tiger stands up behind the wielder, raises its paw as they raise the axe, and brings it down as they do. Once.

  0.00  low in the dark behind them, nothing of it but stripes and eyes
  0.10  up on its hind legs, all the height of it
  1.10  the right paw goes up over its head; 1.50 and nothing moves
  LAND  the paw, with all of its weight; the paw comes down on the origin (heads go to -z, as in the other models)
  2.95  the head comes up out of it, and it roars; the wind takes it

    python3 tools/tigerblow3d.py RP BP"""
import json, math, os, sys
from types import SimpleNamespace
import numpy as np
import tigermove as TM, dragon3d as D
from beastmove import curve, ss, R, Rig
from qiart import fbm, noise
V = TM.V; SIZE = 5.94; LAND, LIFE = 2.30, 4.85
HIND = 58.0                                                             # (units behind the place it strikes, that its hind feet stand)
def rig(): D.build() if not D.BONES else None; return Rig(D.BONES)
def feet(P): return {"FL": V(-8.2, 2.2, -13), "FR": V(8.2, 2.2, -10), "HL": V(-8.0, 2.2, 22), "HR": V(8.0, 2.2, 26)}
SLOW = 0.40                                                             # (so much of it that it does not hurry: up to where nothing moves, all of it takes this much longer)
LAND_, LIFE_ = 1.90, 4.45
def blow(dt=1 / 60):
    """As `acted`, at the pace of a thing that size."""
    T, rot, body, size, foot, plant, short = acted(dt); from beastmove import unwrap; t = np.arange(0, LIFE + 1e-6, dt); q = np.where(t < 1.6 + SLOW, t * 1.6 / (1.6 + SLOW), t - SLOW); at = lambda v: np.stack([np.interp(q, T, np.asarray(v, float)[:, j]) for j in range(np.asarray(v).shape[1])], 1)
    return t, {n: at(unwrap(v)) for n, v in rot.items()}, at(body), np.interp(q, T, size) if np.ndim(size) == 1 else at(size), {k: at(v) for k, v in foot.items()}, {k: np.interp(q, T, v) for k, v in plant.items()}, at(short)
def acted(dt=1 / 60):
    G = rig(); T = np.arange(0, LIFE_ + 1e-6, dt); n = len(T); c = lambda *k, soft=0.045: curve(list(k), T, soft); home = feet(G.P); E = LIFE_; Pb = G.P["body"]; still = 0 * T; L = LAND_
    pitch = c((0, 2), (0.12, 4), (0.55, 42), (0.95, 58), (1.20, 58), (1.50, 60), (L - 0.16, 62), (L - 0.09, 44), (L - 0.02, 14), (L + 0.08, 3), (L + 0.30, 7), (2.75, 8), (3.05, 9), (3.3, 5), (E, 4), soft=0.035)
    # where the hips are, and the rest of it is hung from that
    hy = c((0, 19), (0.12, 18), (0.55, 25), (0.95, 28), (1.50, 30), (L - 0.16, 29), (L - 0.05, 31), (L + 0.10, 25), (2.75, 25.5), (3.05, 28), (E, 28.5), soft=0.04); hz = HIND + c((0, 5), (0.5, 6), (0.95, 6), (1.50, 9), (L - 0.16, 10), (L - 0.02, -6), (L + 0.10, -9), (2.75, -8), (3.05, -5), (E, -5), soft=0.04)
    roll = c((0, 0), (1.05, 0), (1.45, -5), (L - 0.16, -6), (L, 6), (2.7, 4), (3.1, 0), (E, 0), soft=0.035); turn = c((0, 0), (1.05, 0), (1.45, 9), (L - 0.16, 10), (L, -7), (2.7, -6), (3.1, 0), (E, 0), soft=0.035)
    hip = np.stack([R(-pitch[i], -turn[i], roll[i]) @ (V(0, 30, 28) - Pb) for i in range(n)]); b = np.stack([-hip[:, 0], hy - Pb[1] - hip[:, 1], hz - Pb[2] - hip[:, 2]], 1)
    bow = c((0, 16), (0.5, -4), (0.95, 14), (1.45, -4), (L - 0.16, -8), (L - 0.02, 10), (L + 0.12, 8), (2.7, 4), (3.05, -9), (E, -6), soft=0.035); twist = c((0, 0), (1.05, 0), (1.45, 24), (L - 0.16, 28), (L, -20), (2.7, -15), (3.1, 0), (E, 0), soft=0.035); lean = c((0, 0), (1.05, 0), (1.45, -8), (L - 0.16, -9), (L, 8), (2.7, 6), (3.1, 0), (E, 0), soft=0.035)
    breath = 1.2 * np.sin(2 * np.pi * T / 1.2) * ss((T - 2.1) / 0.3); shake = np.sin(2 * np.pi * 9 * T) * ss((T - 3.1) / 0.1) * (1 - ss((T - 4.0) / 0.25))
    hp = c((0, -6), (0.5, 4), (0.95, -20), (1.5, -32), (L - 0.12, -34), (L, -8), (2.7, -4), (2.95, 14), (3.12, 2), (E, 2)) + 1.1 * shake; ht = c((0, 0), (1.45, 4), (L, 6), (2.7, 4), (3.05, 0), (E, 0)); hr = c((0, 0), (1.45, 5), (L, -5), (2.8, 0), (E, 0))
    jaw = c((0, 3), (0.9, 5), (1.35, 24), (L - 0.14, 30), (L - 0.02, 40), (L + 0.2, 30), (2.7, 18), (2.92, 18), (3.08, 44), (3.7, 40), (E, 16)) + 1.4 * shake; ear = c((0, -14), (0.9, -8), (1.5, -20), (L, -26), (2.7, -10), (3.05, -26), (E, -22))
    own = lambda off: np.stack([Pb + b[i] + R(-pitch[i], -turn[i], roll[i]) @ (off[i] - Pb) for i in range(n)])
    # the off paw hangs at its chest, then takes the weight; the other goes up over the head, and comes down with everything behind it
    air = {"FL": c((0, V(0, 2, 0)), (0.45, V(0, 13, -9)), (0.95, V(-3, 3, -1)), (1.45, V(-7, -4, 3)), (L - 0.12, V(-7, -5, 3)), (L, V(0, 2, -8)), (E, V(0, 0, -6)), soft=0.04), "FR": np.zeros((n, 3)), "HL": np.zeros((n, 3)), "HR": np.zeros((n, 3))}
    up = own(c((0, V(8.4, 4, -10)), (0.45, V(9, 15, -21)), (0.95, V(9.5, 17, -24)), (1.12, V(19, 22, -34)), (1.32, V(20, 38, -38)), (1.50, V(20, 45, -34)), (L - 0.16, V(20, 47, -32)), (L - 0.09, V(19, 44, -34)), (L, V(9, 30, -38)), (E, V(9, 20, -36)), soft=0.03)); e = ss((T - L + 0.10) / 0.10)[:, None]; arm = up * (1 - e) + V(5.0, 2.2, 0) * e
    down = {"HL": [(-1, E + 1, -12.5, HIND + 2)], "HR": [(-1, L - 0.10, 12.5, HIND + 9), (L + 0.10, E + 1, 11.5, HIND - 3)], "FL": [(-1, 0.16, -8.6, HIND - 34), (L + 0.05, E + 1, -10.5, 7)], "FR": [(-1, 0.05, 8.6, HIND - 31), (L, E + 1, 5.0, 0)]}
    m = SimpleNamespace(T=T, n=n, G=G, c=c, size=np.ones(n), dx=b[:, 0], dy=b[:, 1], dz=b[:, 2], y=still, z=still, pitch=pitch, roll=roll, turn=turn, bow=bow, twist=twist, lean=lean, breath=breath, heave=still, hp=hp, ht=ht, hr=hr, jaw=jaw, ear=ear, home=home, down=down, air=air, bend={"F": c((0, 0), (0.45, 50), (0.95, 50), (L - 0.12, 42), (L, 0), (E, 0)), "H": still},
        arm=arm, armb=c((0, 0), (0.45, 55), (0.95, 60), (1.32, 40), (1.5, 48), (L - 0.14, 44), (L - 0.05, -30), (L, 0), (E, 0), soft=0.03), want_x=c((0, 10), (0.9, -14), (1.5, 12), (L, -10), (2.8, 12), (E, -4)), want_y=c((0, 4), (0.5, 30), (0.95, 48), (1.5, 58), (L - 0.1, 55), (L, 40), (L + 0.35, 12), (3.0, 20), (E, 8)), floor=(L - 0.06, E + 1), reach=(0.06, L), held=(1.1, L), hook=([0, 0.5, 1.2, 1.5, L - 0.12, L], [0, 14, 18, 16, 10, 0]), step=(4, 4), eased=-9, armed=0)
    return TM.act(m)

# ---------------------------------------------------------------- the skins: with less and less between the stripes, and then without them
def skins(tex=None):
    """full; f1, f2: the white gone from its tail forward; bare: stripes, eyes, claws; g1..g3: these too, from the tail on, as a brush runs dry."""
    t, _, _ = D.build(); tex = np.asarray((tex or t).convert("RGBA")).copy(); Hh, Ww = tex.shape[:2]; VV, U, Q = D.posed({}); mid = VV[Q].mean(1)[:, 2]; o = np.clip((mid + 48) / 110, 0, 1); thr = np.zeros((Hh, Ww)); a = np.floor(U[Q].min(1) + 0.02).astype(int); b = np.ceil(U[Q].max(1) - 0.02).astype(int)
    for (x0, y0), (x1, y1), w in zip(a, b, o): thr[y0:y1, x0:x1] = np.maximum(thr[y0:y1, x0:x1], w)
    yy, xx = np.mgrid[0:Hh, 0:Ww].astype(float); g = np.random.default_rng(5); thr = 0.62 * thr + 0.38 * np.clip(0.5 + (fbm(xx * 0.10, yy * 0.9, 9, 3) - 0.5) * 2.1, 0, 1)      # (it goes in strokes)
    c = tex[..., :3].astype(float); lum = c @ [0.3, 0.59, 0.11]; gold = (c[..., 0] > 150) & (c[..., 1] > 95) & (c[..., 2] < 120) & (c[..., 0] > c[..., 2] + 70); ink = lum < 62; cool = c[..., 0] < c[..., 2] + 14; keep = (ink & cool | gold) & (tex[..., 3] > 0)
    # what is never seen from outside (the cuboids stand in one another) would show between the stripes: a black heap
    out = seen(VV, Q); hid = np.zeros((Hh, Ww), bool)
    for (x0, y0), (x1, y1), v in zip(a, b, out):
        if not v: hid[y0:y1, x0:x1] = True
    for (x0, y0), (x1, y1), v in zip(a, b, out):
        if v: hid[y0:y1, x0:x1] = False
    dry = np.clip(0.5 + (fbm(xx * 0.16, yy * 1.3, 31, 3) - 0.5) * 2.4, 0, 1) > 0.80                                     # (a little of the white, as a dry brush leaves it)
    def cut(fur, ink_): o_ = tex.copy(); o_[~keep & (thr > fur) & ~(dry & (ink_ > 1)), 3] = 0; o_[keep & (thr > ink_) & (~gold | (ink_ < 0.3)), 3] = 0; o_[hid, 3] = 0; return o_
    whole = tex.copy(); return {"full": whole, "f1": cut(0.62, 9), "f2": cut(0.36, 9), "bare": cut(-1, 9), "g1": cut(0.70, 0.74), "g2": cut(0.52, 0.55), "g3": cut(0.34, 0.36), "g4": cut(0.18, 0.19)}
def seen(VV, Q, n=14, res=420):
    """Which faces of the resting model can be seen at all, from any side."""
    ok = np.zeros(len(Q), bool); mid = VV.mean(0); P = (VV - mid) / np.abs(VV - mid).max(); g = (1 + 5 ** 0.5) / 2; tri = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); idx = np.tile(np.arange(len(Q)), 2)
    for k in range(n):
        y = 1 - 2 * (k + 0.5) / n; a = 2 * np.pi * k / g; d = V(math.sqrt(1 - y * y) * math.cos(a), y, math.sqrt(1 - y * y) * math.sin(a)); u = np.cross(d, V(0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(u, d); q = np.stack([P @ u, P @ w, P @ d], 1); q[:, :2] = (q[:, :2] * 0.29 + 0.5) * res; zb = np.full((res, res), -9.0); ib = np.full((res, res), -1)
        for (i0, i1, i2), f in zip(tri, idx):
            A, B, C = q[i0], q[i1], q[i2]; den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            xa, xb, ya, yb = int(min(A[0], B[0], C[0])), int(max(A[0], B[0], C[0])) + 1, int(min(A[1], B[1], C[1])), int(max(A[1], B[1], C[1])) + 1; gx = np.arange(xa, xb + 1)[None] + 0.5; gy = np.arange(ya, yb + 1)[:, None] + 0.5
            l0 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / den; l1 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / den; z = l0 * A[2] + l1 * B[2] + (1 - l0 - l1) * C[2]; m = (l0 >= 0) & (l1 >= 0) & (l0 + l1 <= 1) & (z > zb[ya:yb + 1, xa:xb + 1]); zb[ya:yb + 1, xa:xb + 1][m] = z[m]; ib[ya:yb + 1, xa:xb + 1][m] = f
        ids, cnt = np.unique(ib[ib >= 0], return_counts=True); ok[ids[cnt > 1]] = True
    return ok
ORDER = ("bare", "f2", "f1", "full", "g1", "g2", "g3", "g4")
FILL, EMPTY = (0.32, 1.00), (4.15, 4.85)              # (s: from stripes to the whole of it; and out of it again)
def skin_at(t):
    if t < FILL[0]: return 0
    if t < EMPTY[0]: return min(3, 1 + int((t - FILL[0]) / (FILL[1] - FILL[0]) * 2.999))
    return min(7, 4 + int((t - EMPTY[0]) / (LIFE - EMPTY[0]) * 3.999))
def mesh(S, tex, t, size=SIZE):
    """For a picture: as it stands at `t`, in blocks (right, up, and away -z)."""
    T, rot, body = S[:3]; i = min(len(T) - 1, int(round(t / T[1]))); VV, U, Q = D.posed({n: tuple(v[i]) for n, v in rot.items()}); return (VV + body[i]) * size / 16, U, Q, tex

def neg(tex): import oneblow3d as B; return B.turned_about(tex)
def write(rp, bp):
    import oneblow3d as B; from beastmove import bake, unwrap
    t, geo, _ = D.build(); S = skins(); T, rot, body, *_ = blow(1 / 60); k = slice(None, None, 2); bones = bake(T[k], {n: unwrap(v)[k] for n, v in rot.items()}, {"body": body[k]}, tol=0.15); bones["tiger"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}
    for n, v in TM.BK.extra.items(): bones.setdefault(n, v)
    geo["minecraft:geometry"][0]["description"].update({"identifier": "geometry.bw.tiger_blow", "visible_bounds_width": 160, "visible_bounds_height": 120, "visible_bounds_offset": [0, 6, 0]}); q = "query.life_time"
    skin = f"{q} < {FILL[0]} ? 0 : ({q} < {LAND - 0.02:.2f} ? math.min(3, 1 + math.floor(({q} - {FILL[0]}) / {(FILL[1] - FILL[0]) / 2.999:.4f})) : ({q} < {LAND + B.FLASH:.2f} ? 8 : ({q} < {EMPTY[0]} ? 3 : math.min(7, 4 + math.floor(({q} - {EMPTY[0]}) / {(LIFE - EMPTY[0]) / 3.999:.4f})))))"
    B.store(rp, bp, "tiger_blow", [S[n] for n in ORDER] + [neg(S["full"])], geo, {n: v for n, v in bones.items() if n in D.BONES}, T[-1], LIFE, skin, ("White Tiger", "백호")); print("tiger_blow", sum(len(v) if isinstance(v, dict) else 1 for b in bones.values() for v in b.values()), "keys")
if __name__ == "__main__": write(*sys.argv[1:3])
