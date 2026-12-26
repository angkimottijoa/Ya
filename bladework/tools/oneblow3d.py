"""What the One Blow (일격; tools/tigerblow3d.py, BP/scripts/tiger.js oneBlow) is struck in, and what it does, in the round. Ink, and the white of the paper; no other colour.

  bw:blow_night    a night of ink over the field and on the ground of it, so that the White Tiger is the one white thing there; when the ground is split it is split along the same line, and its halves fall away to either side
  bw:blow_ground   the ground gone in under the paw, in the shape of the paw; the earth thrown up about it, a wave of it going out on every side; and one crack, running

Space here: blocks, x to the wielder's right, y up, z ahead; the origin is where the paw comes down.
    python3 tools/oneblow3d.py RP BP"""
import json, math, os, random, sys
import numpy as np
from PIL import Image
import skysea3d as K, waterdragon3d as W3                               # (which sets the measure they share: eight units to a block, set down at size 2)
from qiart import fbm, noise
V = lambda *a: np.array(a, float); ss = K.ss; TAU = 2 * math.pi; U = K.U; TW, TH = 1024, 512
PAPER, WARM, WASH, DEEP, SLATE, NAVY, INK, BLACK = ((255, 253, 246), (236, 232, 220), (196, 205, 212), (140, 156, 174), (84, 98, 122), (44, 52, 80), (24, 27, 48), (11, 11, 22))
def grid(w, h): y, x = np.mgrid[0:h, 0:w].astype(float); return x, y
def tones(q, cols): return np.array(cols, float)[np.clip((np.clip(q, 0, 0.9999) * len(cols)).astype(int), 0, len(cols) - 1)]
def ramp(q, a, b, steps): q = np.floor(np.clip(q, 0, 0.9999) * steps) / (steps - 1); return np.array(a, float) * (1 - q[..., None]) + np.array(b, float) * q[..., None]

# ---------------------------------------------------------------- the night
HIT = 2.60                                                              # (s: from when the night begins to close, to the blow: the paw lands with it, tools/tigerblow3d.py)
FLASH = 0.12
NIGHT = dict(come=0.72, burst=3.80, dust=4.72, gone=5.20)
R0, MID, NS = 46.0, -4.0, 512                                           # (its picture is 512 by 512)
unit = lambda v: v / np.linalg.norm(v)
def polar(a, e): return np.stack([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)], -1)      # (a: from ahead, to the wielder's right)
CAP = 78                                                                # (deg: above this it is flat)
def texels():
    """Which way each point of the picture lies from the middle, and whether it is sky: rows 0-150 the right half, from behind them (0) to ahead (512) and from overhead down; 150-300 the left; 400-464 the flat of it overhead, right and left."""
    y, x = np.mgrid[0:NS, 0:NS].astype(float); D_ = np.zeros((NS, NS, 3)); on = np.zeros((NS, NS), bool)
    for k, sg in enumerate((1, -1)):
        q = slice(150 * k, 150 * k + 150); a = math.pi * (1 - (x[q] - 1) / 510); e = np.radians(90 - 93 * (y[q] - 150 * k - 1) / 148); D_[q] = polar(a, e) * [sg, 1, 1]; on[q] = True
        q = (slice(400, 464), slice(64 * k, 64 * k + 64)); d = np.stack([sg * (x[q] - 64 * k) / 64 * 10.6, 0 * x[q] + 45.0, (y[q] - 432) / 32 * 10.6], -1); D_[q] = d / np.linalg.norm(d, axis=-1, keepdims=True); on[q] = True
    return D_, on
# the claws: where the middle of each four is (deg from ahead, to the right; deg up), which way they tear, how long and how broad. One four of them where whoever looks on from before them sees it; one ahead of the wielder
CLAWS = [((-141, 31), -122, 0.98, 0.085, 0.245), ((14, 33), -122, 0.80, 0.066, 0.20)]
def claw_field(D_):
    """For each of the four: how far within its gash a point lies (over 0: in it), and how far along it, 0 to 1."""
    o = []; y, x = np.mgrid[0:NS, 0:NS].astype(float); nz = (fbm(x * 0.16, y * 0.16, 41, 3) - 0.5) * 0.045
    for k in range(4):
        best = np.full((NS, NS), -9.0); along = np.zeros((NS, NS))
        for (a, e), way, L, W, gap in CLAWS:
            C = polar(math.radians(a), math.radians(e)); Rt = unit(np.cross(C, V(0, 1, 0))) * -1; Up = np.cross(C, Rt); Up = Up if Up[1] > 0 else -Up; Rt = Rt if Rt @ np.cross(V(0, 1, 0), C) > 0 else -Rt; dc = D_ @ C; ok = dc > 0.25; X, Y = (D_ @ Rt) / np.where(ok, dc, 1), (D_ @ Up) / np.where(ok, dc, 1); w = math.radians(way); u = X * math.cos(w) + Y * math.sin(w); v = -X * math.sin(w) + Y * math.cos(w)
            l = L * (0.82, 1.0, 0.96, 0.70)[k]; c0 = (0.06, -0.05, 0.02, 0.12)[k]; q = (u - c0) / l; r = v - (k - 1.5) * gap - 0.20 * u * u; hw = W * (0.8, 1.0, 0.95, 0.65)[k] * np.clip(1 - np.abs(q), 0, 1) ** 0.62 * (1 - 0.25 * q); f = np.where(ok & (np.abs(q) < 1), hw - np.abs(r + nz * 0.8) + nz * 0.5, -np.hypot(np.maximum(np.abs(r) - hw, 0), np.maximum(np.abs(q) - 1, 0) * l) - 0.002); f = np.where(ok, f, -9); m = f > best; best[m] = f[m]; along[m] = (q[m] + 1) / 2
        o.append((best, along))
    return o
def seeds(n, seed):
    r = np.random.default_rng(seed); g = (1 + 5 ** 0.5) / 2; o = []
    for k in range(n): y = 0.02 + 0.97 * (k + 0.5) / n; a = 2 * math.pi * k / g + r.uniform(-.5, .5); y = np.clip(y + r.uniform(-.05, .05), 0, 1); o.append((math.sqrt(1 - y * y) * math.cos(a), y, math.sqrt(1 - y * y) * math.sin(a)))
    return np.array(o)
SHARDS, SPLINTERS = seeds(46, 3), seeds(230, 4)
def cells(D_, P, rough, seed):
    """The piece each point belongs to, and how near it is to the edge of it; `rough`: how crooked the edges run."""
    y, x = np.mgrid[0:NS, 0:NS].astype(float); w = np.stack([fbm(x * 0.09, y * 0.09, seed + i, 3) - 0.5 for i in range(3)], -1); Q = D_ + rough * w; d = np.sqrt(np.maximum(((Q[..., None, :] - P) ** 2).sum(-1), 0)); i = np.argsort(d, -1)[..., :2]; a, b = np.take_along_axis(d, i[..., :1], -1)[..., 0], np.take_along_axis(d, i[..., 1:2], -1)[..., 0]; return i[..., 0], (b - a) / 2
# what is seen when (s): the claws, one after another, each running on through; then the cracks out from them, a jerk at a time; it bursts with the roar; and the pieces go to dust
STAGE = [(2.80, 0.55, 0.0), (2.85, 1.0, 0.0), (2.90, 1.55, 0.02), (2.95, 2.0, 0.04), (3.00, 2.6, 0.05), (3.05, 4.0, 0.10), (3.17, 4.0, 0.24), (3.27, 4.0, 0.42), (3.44, 4.0, 0.70), (3.56, 4.0, 9.0)]
DUST = 3
def night_picture():
    """The sky, as `texels` says; 302-398 the ground, out from the middle."""
    o = np.zeros((NS, NS, 4)); o[..., 3] = 255; D_, on = texels(); e = np.degrees(np.arcsin(np.clip(D_[..., 1], -1, 1))); a = np.arctan2(D_[..., 0], D_[..., 2]); q = 1 - e / 90; y, x = np.mgrid[0:NS, 0:NS].astype(float); n = fbm(np.abs(a) * 1.9, e * 0.16, 3, 4); g = fbm(np.abs(a) * 1.3 + 3, e * 1.6, 5, 3)
    c = ramp(np.clip((q - 0.45) / 0.55, 0, 1) ** 1.6 + 0.10 * (n - 0.5), (10, 10, 24), (58, 68, 100), 9) * (1 + (g - 0.5) * 0.16)[..., None]; o[on, :3] = c[on]
    x, y = grid(NS, 98); x, y = x * 2, y * 2; q = y / 196; n = fbm(x * 0.02, y * 0.03, 8, 4); c = ramp(np.clip(1 - q * 1.25, 0, 1) ** 1.2 * 0.8 + 0.22 * (n - 0.5), (13, 13, 27), (52, 58, 84), 7); g = np.abs(fbm(x * 0.012, y * 0.012, 9, 4) - 0.5) < 0.012; c[g] = (30, 32, 54); o[302:400, :, :3] = c; return np.clip(o, 0, 255).astype(np.uint8)
def night_skins():
    """0 the night; 1 the instant of the blow; then as in STAGE; then dust."""
    tex = night_picture(); o = [tex, turned_about(tex, True)]; D_, on = texels(); F = claw_field(D_); y, x = np.mgrid[0:NS, 0:NS].astype(float); _, big = cells(D_, SHARDS, 0.16, 50); _, fine = cells(D_, SPLINTERS, 0.10, 60); px = math.pi / 510; near = np.max([f for f, _ in F], 0); jag = fbm(x * 0.05, y * 0.05, 70, 3) - 0.5; far = -near + 0.35 * jag      # (how far the cracks have to come)
    for _, claws, reach in STAGE:
        t = tex.copy(); hole = np.zeros((NS, NS), bool); rim = hole.copy(); dark = hole.copy(); whole = reach > 5
        if reach > 0:
            thick = np.clip((reach - far) / 0.30, 0, 1) if not whole else np.ones((NS, NS)) * 1.25; on_ = far < reach; m = on_ & (fine < px * (0.35 + 0.55 * thick)); t[m & on] = (*WASH, 255); m = on_ & (big < px * (0.6 + 1.5 * thick)); rim |= m; dark |= on_ & (big < px * (1.7 + 1.9 * thick)); hole |= on_ & (big < px * (1.05 * thick - 0.25)) & (thick > 0.45)
        for k, (f, al) in enumerate(F):
            g = min(1.0, claws - k)
            if g <= 0: continue
            run = al < g if g < 1 else al < 2; end = np.clip((g - al) / 0.18, 0, 1) if g < 1 else 1.0; f_ = np.where(run, f - 0.03 * (1 - end), -9); e = px * (2.0 + 5.0 * noise(x * 0.13, y * 0.13, 80 + k) + 2 * noise(x * 0.5, y * 0.5, 90 + k)); hole |= f_ > 0; rim |= f_ > -e; dark |= f_ > -e - 2.2 * px
        t[dark & on, :3] = BLACK; t[rim & on, :3] = PAPER; t[(rim & on) & (noise(x * 0.35, y * 0.35, 77) > 0.74), :3] = WARM; t[hole & on, 3] = 0; o.append(t)
    last = o[-1]; g = np.clip(0.5 + (fbm(x * 0.10, y * 0.10, 21, 3) - 0.5) * 1.9, 0, 1) * 0.7 + 0.3 * noise(np.floor(x / 2), np.floor(y / 2), 22); lo, hi = np.percentile(g, [1, 99]); g = (g - lo) / (hi - lo)
    for k in range(DUST): t = last.copy(); t[g < (k + 0.8) / (DUST + 0.15), 3] = 0; o.append(t)
    for k, t in enumerate(o[2:]):                                        # (the night on the ground goes as the sky breaks)
        w = (k - 4) / 6; t[302:400][g[302:400] < w, 3] = 0
    return o
def night_when(): return [(0, 0), (HIT - 0.02, 1), (HIT + FLASH, 0)] + [(t, 2 + k) for k, (t, *_) in enumerate(STAGE)] + [(NIGHT["dust"] + (NIGHT["gone"] - NIGHT["dust"]) * k / DUST, 2 + len(STAGE) + k) for k in range(DUST)]
def night_at(t): return [k for a, k in night_when() if a <= max(t, 0)][-1]
def molang(L, q="query.life_time"):
    """Of a list of (from when, which), what the game is to reckon."""
    return L[0][1] if len(L) == 1 else f"{q} < {L[len(L) // 2][0]:.3f} ? ({molang(L[:len(L) // 2], q)}) : ({molang(L[len(L) // 2:], q)})"
def night():
    M = K.Mesh(); T = np.arange(0, NIGHT["gone"] + 0.04, 1 / 30); A = {}; r = random.Random(9); D_, _ = texels(); els = list(range(-3, CAP + 1, 9)); piece, _e = cells(D_, SHARDS, 0.16, 50); mid = polar(math.radians(CLAWS[0][0][0]), math.radians(CLAWS[0][0][1]))
    lid = {1: M.bone("skyR", None, (0, 0, MID)), -1: M.bone("skyL", None, (0, 0, MID))}; have = {}
    def shard(sg, k):
        if (sg, k) not in have: P = SHARDS[k] * R0 + V(0, 0, MID); have[sg, k] = (M.bone(f"shard{k}{'R' if sg > 0 else 'L'}", lid[sg], tuple(P)), P)
        return have[sg, k][0]
    for h, sg in enumerate((1, -1)):
        for j in range(len(els) - 1):
            NA = 18 if els[j + 1] < 50 else 12 if els[j + 1] < 70 else 9; at = lambda i, e: V(*(polar(math.pi * (1 - i / NA), math.radians(e)) * [sg, 1, 1] * R0)) + V(0, 0, MID); u = lambda i: 1 + 510 * i / NA; v = lambda e: 150 * h + 1 + 148 * (90 - e) / 93
            for i in range(NA): k = piece[min(NS - 1, int(v((els[j] + els[j + 1]) / 2))), min(NS - 1, int(u(i + 0.5)))]; w0, w1 = math.cos(math.radians(els[j])), math.cos(math.radians(els[j + 1])); M.plate(shard(sg, k), [at(i, els[j + 1]), at(i + 1, els[j + 1]), at(i + 1, els[j]), at(i, els[j])], (u(i), v(els[j + 1]), u(i + 1), v(els[j])), thick=0.1, lap=1.05, wide=2.06 * w0 / (w0 + w1))
        for i in range(4):                                               # (overhead)
            for q in range(2): x0, x1 = 5.3 * q - (0.12 if not q else 0), 5.3 * (q + 1); z0 = -10.6 + 5.3 * i; k = piece[int(400 + 16 * i + 8), int(64 * h + 32 * q + 16)]; p = lambda x, z: V(sg * x, 44.95 + 0.05 * q, MID + z); M.plate(shard(sg, k), [p(x0, z0), p(x1, z0), p(x1, z0 + 5.3), p(x0, z0 + 5.3)], (64 * h + 32 * q, 400 + 16 * i, 64 * h + 32 * q + 32, 416 + 16 * i), thick=0.05, lap=1.03)
        f = M.bone(f"floor{'RL'[h]}", None, (0, 0, MID)); rr = [0, 7, 16, 28, R0]
        for i in range(8):
            for j in range(4):
                p = lambda k, m: V(sg * rr[m] * math.sin(math.pi * (1 - k / 8)), 0.05, MID + rr[m] * math.cos(math.pi * (1 - k / 8))); u = lambda k: 1 + 510 * k / 8; v = lambda m: 303 + 95 * rr[m] / R0
                M.plate(f, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], (u(i), v(j), u(i + 1), v(j + 1)), thick=0.02, lap=1.02, wide=(1.0 if j else 1.9) + (0.45 if j == 1 else 0.25))
        o = np.clip(T / 0.55, 0.0, 1) ** 0.8; A[f] = {"scale": np.stack([o, 0 * T + 1, o], 1)}; c = np.clip(T / NIGHT["come"], 0, 1); A[lid[sg]] = {"rotation": np.stack([0 * T, 0 * T, -sg * 104 * (1 - (1 - (1 - c) ** 2.4))], 1)}      # (it shuts over them from either side, as two lids do)
    # with every crack that reaches a piece it gives a little, and holds; then with the roar all of it goes, outward from the claws: heavy, each piece turning over in its own way
    for (sg, k), (b, P) in have.items():
        d = unit(P - V(0, 0, MID)); away = math.acos(np.clip(d @ mid, -1, 1)); jolt = 0 * T; tilt = 0 * T
        for t0, _, reach in STAGE[3:]:
            if away < 0.35 + 1.6 * min(reach, 1.9): z = r.uniform(0.12, 0.42); jolt += z * np.interp(T - t0, [0, 0.034, 0.10], [0, 1.5, 1]); tilt += r.uniform(-1.1, 1.1) * np.interp(T - t0, [0, 0.034, 0.1], [0, 1.4, 1])
        q = np.maximum(0, T - NIGHT["burst"] - 0.13 * away - r.uniform(0, 0.08)); flat_ = V(d[0], 0, d[2]); vel = d * r.uniform(5, 11) + flat_ * 7 + V(0, r.uniform(0, 5), 0); g = r.uniform(24, 34); A[b] = {"position": shift(jolt[:, None] * d + vel[None] * q[:, None] - V(0, g / 2, 0)[None] * (q ** 2)[:, None]), "rotation": turns(unit(np.cross(d, V(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))), tilt + r.uniform(35, 110) * q ** 1.25)}
    return M, T, A

# ---------------------------------------------------------------- the ground, and the rock under it
TILE, KINDS = 128, 8                                                    # (the picture: rows of stone - lit, half lit, in shade, and as it is where it broke - eight of each)
def ground_picture():
    o = np.zeros((TH, TW, 4)); o[..., 3] = 255; x, y = grid(TILE, TILE)
    TONE = ((DEEP, (118, 134, 154), (100, 115, 138), SLATE), ((72, 85, 110), (60, 71, 97), (54, 64, 90), NAVY), ((40, 46, 73), (33, 38, 62), (27, 31, 53), INK))
    for row, cols in enumerate(TONE):
        for k in range(KINDS):                                          # beds of stone, one on another, and the cracks across them
            q = 40 * row + k; tilt = 0.25 * math.sin(k * 2.1); n = fbm(x * 0.03 + 9 * k, y * 0.03, q, 4); bed = (y + tilt * x + 26 * n) / 22 + 0.3 * k; f = bed % 1.0; c = tones(0.10 + 0.55 * np.modf(np.floor(bed) * 0.618 + 0.3)[0] + 0.55 * (n - 0.4), cols)
            c[f < 0.10] = np.array(cols[-1]) * 0.55; c[(f > 0.10) & (f < 0.19)] = np.array(cols[0]) * 0.96; v = np.abs(fbm(x * 0.045 + 31, y * 0.012 + 5 * k, q + 7, 3) * 7 % 1.0 - 0.5) < 0.045; c[v] = np.array(cols[-1]) * 0.5
            e = 2 + 3 * noise(x * 0.09 + y * 0.09, x * 0 + k, q + 3); c[y < e] = WASH if row == 0 else np.array(cols[0]) * 1.05; c[x < e * 0.8] = INK; o[row * TILE:(row + 1) * TILE, k * TILE:(k + 1) * TILE, :3] = c
    for k in range(KINDS):                                              # where it broke: white, faceted like a struck flint, every line of it running out from one place
        ox, oy = 128 * noise(np.array([[k * 1.7]]), np.array([[0.3]]), 5)[0, 0], 128 * noise(np.array([[k * 1.3]]), np.array([[4.0]]), 6)[0, 0]; dx, dy = x - ox, y - oy; a, d = np.arctan2(dy, dx), np.hypot(dx, dy); n = fbm(x * 0.05 + 7 * k, y * 0.05, 200 + k, 3); fac = np.floor(a * 3.2 + 1.4 * np.floor(d / 26 + 1.2 * n)); m = np.modf(np.abs(np.sin(fac * 12.9 + k)) * 43.7)[0]
        c = tones(m, (PAPER, PAPER, PAPER, WARM, WASH, DEEP)); g = np.abs((a * 3.2 + 1.4 * np.floor(d / 26 + 1.2 * n)) % 1.0 - 0.5) > 0.47; c[g & (d > 10)] = SLATE; g = np.abs((d / 26 + 1.2 * n) % 1.0) < 0.05; c[g] = NAVY; c[(x < 2) | (y < 2)] = INK; o[3 * TILE:4 * TILE - 24, k * TILE:(k + 1) * TILE, :3] = c[:TILE - 24]
    x, y = grid(TW, 24); n = fbm(x * 0.03, y * 0.05, 14, 4); o[TH - 24:, :, :3] = np.where((n > 0.6)[..., None], (22, 22, 40), BLACK); return np.clip(o, 0, 255).astype(np.uint8)
PIT = lambda r: (lambda u: (u, TH - 22, u + 60, TH - 2))(r.randrange(0, 950))
NORM = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
FF = np.diag(K.F_)
def stone(M, b, c, size, R, r, broke=(), dark=0):
    """A block of stone. c its middle, size, R its own three ways (columns) in blocks as they are said here; broke: the ways its broken faces look."""
    F = FF @ R @ FF; s = V(*size) * U; faces = []
    for nm, nn in NORM.items():
        n = (F @ V(*nn)) * K.F_; row = 3 if any(n @ unit(w) > 0.80 for w in broke) else min(2, dark + (0 if n[1] > 0.42 else 2 if n[1] < -0.45 or n @ V(0.62, 0.2, 0.75) < 0.05 else 1)); ax = int(np.argmax(np.abs(nn))); w, h = [(s[2], s[1]), (s[0], s[2]), (s[0], s[1])][ax]; m = TILE - 26 if row == 3 else TILE - 2; faces.append((nm, (r.randrange(KINDS) * TILE + 0.5, row * TILE + 0.5, min(m, w / U * 22), min(m, h / U * 22)), None))
    M.B[b]["cubes"].append(dict(c=np.asarray(c, float) * K.F_ * U, s=s, F=F, faces=faces))
def frame(x, y): x = unit(x); y = unit(y - x * (x @ y)); return np.stack([x, y, np.cross(x, y)], 1)      # (its own x, and as nearly as may be its own y)
def about(w, deg): w = unit(w); a = np.radians(deg); X = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); return np.eye(3) + math.sin(a) * X + (1 - math.cos(a)) * X @ X
ZZ = np.diag([1.0, 1, -1])
def turns(w, degs): from beastmove import angles; return np.array([angles(ZZ @ about(w, d) @ ZZ) for d in degs])
def shift(P): return np.asarray(P) * U * [1, 1, -1]
def fly(T, st, v, t0, r, g=22.0, floor=0.1):
    """Thrown from st at t0: up, over, down, and there it lies."""
    q = np.maximum(0, T - t0); P = v[None] * q[:, None] + V(0, -g / 2, 0)[None] * (q ** 2)[:, None]; low = P[:, 1] < floor - st[1]; low &= q > 0.05; i = int(np.argmax(low)) if low.any() else len(T) - 1; P[i:] = P[i]; P[i:, 1] = max(P[i, 1], floor - st[1]) if low.any() else P[i, 1]; w = unit(V(r.uniform(-1, 1), r.uniform(-.3, .3), r.uniform(-1, 1))); return {"position": shift(P), "rotation": turns(w, r.uniform(250, 700) * np.minimum(q, q[i]))}
# the rocks: bearing (deg; 90 is ahead), how far out, how broad, how high, when each comes up, when each goes
ROCKS = [(118, 9.4, 3.0, 5.2, 0.02, 0.16), (148, 8.4, 3.6, 6.6, 0.00, 0.30), (176, 9.6, 3.2, 5.0, 0.03, 0.44), (207, 10.2, 3.0, 6.0, 0.05, 0.24), (163, 13.2, 2.6, 4.2, 0.09, 0.62), (131, 13.4, 3.4, 5.6, 0.08, 0.52), (102, 15.5, 2.8, 4.4, 0.12, 0.70), (68, 13.6, 2.5, 3.0, 0.08, 0.38), (74, 19.5, 2.8, 4.2, 0.16, 0.80), (47, 10.4, 2.2, 2.3, 0.04, 0.34), (22, 9.4, 1.9, 1.7, 0.03, 0.20), (222, 14.0, 3.2, 5.4, 0.09, 0.58), (-52, 16.0, 2.8, 3.6, 0.09, 0.66), (158, 17.5, 3.6, 7.4, 0.14, 0.74), (182, 19.5, 3.4, 6.2, 0.16, 0.84), (195, 15.0, 2.7, 3.9, 0.12, 0.78), (112, 21.0, 3.0, 5.0, 0.18, 0.88)]
CRUNCH = [(0.0, 0.0), (0.025, 0.30), (0.075, 0.33), (0.10, 0.62), (0.16, 0.66), (0.19, 1.06), (0.26, 1.0), (9, 1.0)]      # (a rock does not open: it gives, holds, gives, holds, and goes)
RUN = 32.0                                                              # (blocks the crack goes)
def crack_line(s): return V(0.5 + 1.5 * math.sin(s * 7.0) * s + 0.75 * math.sin(s * 19 + 1), 0, 2.6 + RUN * s)
def crack_wide(s): return 3.1 * (1 - s) ** 0.55 * (0.86 + 0.22 * math.sin(s * 26)) + 0.16
def ground():
    M = K.Mesh(); r = random.Random(5); T = np.arange(0, 3.4, 1 / 30); A = {}; UP = V(0, 1, 0); ev = lambda K_, t: np.interp(t, *zip(*K_))
    M.bone("all", None, (0, 0, 0))
    def heave(t0, h, over=0.16): q = np.clip((T - t0 + 0.034) / 0.085, 0, 1); return (1 - (1 - q) ** 2 + over * np.sin(np.pi * np.clip((T - t0 - 0.03) / 0.20, 0, 1)) - 1) * h
    # ---- the print of the paw: a great pad and four toes gone in, broken all about their edges
    b = M.bone("print", "all", (0, 0, 0))
    for i, ((cx, cz), (rx, rz), tw, n) in enumerate([((0.0, -0.9), (2.9, 2.2), 0.0, 12)] + [((x, z), (1.15, 1.6), a, 7) for x, z, a in ((-3.15, 1.5, -24), (-1.15, 2.9, -7), (1.15, 2.9, 7), (3.15, 1.5, 24))]):
        a0 = math.radians(tw); rim = lambda a, k=1.0, y=0.0: V(cx + (rx * k * math.cos(a) * math.cos(a0) + rz * k * math.sin(a) * math.sin(a0)), y, cz + (-rx * k * math.cos(a) * math.sin(a0) + rz * k * math.sin(a) * math.cos(a0)))
        for k in range(3): w = (0.98, 0.80, 0.45)[k]; e = (0.42, 0.72, 0.95)[k]; M.plate(b, [rim(math.pi / 2, e, 0.10) - V(rx * w, 0, 0), rim(math.pi / 2, e, 0.10) + V(rx * w, 0, 0), rim(-math.pi / 2, e, 0.10) + V(rx * w, 0, 0), rim(-math.pi / 2, e, 0.10) - V(rx * w, 0, 0)], PIT(r), thick=0.02 + 0.03 * k, lap=1.0)
        for k in range(n):
            a = TAU * (k + r.uniform(-0.2, 0.2)) / n; out = unit(rim(a) - V(cx, 0, cz)); y_ = about(np.cross(UP, out), -r.uniform(12, 38)) @ UP; z = r.uniform(0.8, 1.25); stone(M, b, rim(a, 1.16, 0.12), (TAU * (rx + rz) / 2 / n * r.uniform(0.8, 1.05), z * 0.75, z * 0.9), frame(np.cross(UP, out), y_), r, broke=(-out,))
    A[b] = {"position": shift(np.stack([0 * T, heave(0, 1.6), 0 * T], 1))}
    # ---- the ground about it: gone down as a bowl does, and what was ground there heaved up on edge all round, slab against slab; and each slab cracked across, and settled
    for w_, (n, rm, L, th, lo, hi) in enumerate(((13, 6.1, 3.3, 1.25, 20, 36), (17, 10.4, 3.5, 1.0, 9, 24))):
        cut = [math.pi / 2 + TAU * (k + 0.5 + r.uniform(-0.2, 0.2)) / n for k in range(n)]; cut.append(cut[0] + TAU)
        for k in range(n):
            md = (cut[k] + cut[k + 1]) / 2; out = V(math.cos(md), 0, math.sin(md)); tan = np.cross(UP, out)
            near = abs(math.remainder(md + math.radians(48), TAU)) < 1.35      # (between them and whoever looks on: low, so that they are seen)
            if abs(math.remainder(md - math.pi / 2, TAU)) < (0.30 if w_ == 0 else 0.20) or (w_ and abs(math.remainder(md + math.pi / 2, TAU)) < 0.42): continue      # (there the crack goes out; and there they stand)
            be = r.uniform(lo, hi) * (0.30 if near else 1); yaw = r.uniform(-9, 9); down = about(UP, yaw) @ about(tan, be) @ out; down = down if down[1] < 0 else about(tan, -be) @ out; wd = (cut[k + 1] - cut[k]) * rm * r.uniform(0.92, 1.04); up_ = r.uniform(-0.1, 0.35) - (0.35 if near else 0); t0 = 0.05 * w_ + r.uniform(0, 0.03); c0 = out * rm + UP * (up_ + 0.45 * math.sin(math.radians(be)) * L)
            for q in range(2):                                          # (its near half, the higher; its far half, dropped a little and turned)
                b = M.bone(f"slab{w_}_{k}_{q}", "all", tuple(c0)); l_ = L * (0.5 if q == 0 else 0.62); R_ = frame(about(out, r.uniform(-5, 5)) @ tan, -np.cross(tan, down) if np.cross(tan, down)[1] < 0 else np.cross(tan, down)); stone(M, b, c0 + down * (L * (-0.25 if q == 0 else 0.31)), (wd, th * r.uniform(0.85, 1.2), l_), R_, r, broke=(-out,) if q == 0 else (-out, out))
                t1 = t0 + r.uniform(0.14, 0.5); s_ = np.array([ev(CRUNCH, t - t1) if t > t1 else 0 for t in T]); y = heave(t0, 2.6, 0.22) - (0.10 if q == 0 else 0.38) * s_; A[b] = {"position": shift(np.stack([0 * T, y, 0 * T], 1)), "rotation": turns(tan, (r.uniform(3, 7) if q == 0 else -r.uniform(5, 11)) * s_ * (1 if down[1] < 0 else 1))}
    # ---- the rocks under it, thrown up; and each of them, one after another, split from the top down, the two halves leaning away and what was on top coming off
    for k, (deg, rr, w, h, t0, ts) in enumerate(ROCKS):
        a = math.radians(deg); out = V(math.cos(a), 0, math.sin(a)); tan = about(UP, r.uniform(-28, 28)) @ np.cross(UP, out); fw = np.cross(tan, UP); at = out * rr; lean = about(tan, r.uniform(6, 20) * (1 if (about(tan, 10) @ UP) @ out > 0 else -1)); ax = lean @ UP; fw = lean @ fw
        rk = M.bone(f"rock{k}", "all", tuple(at)); jag = heave(t0, h + 1.2, 0.10); A[rk] = {"position": shift(jag[:, None] * ax[None])}; s_ = np.array([ev(CRUNCH, t - ts) if t > ts else 0 for t in T]); late = np.clip((T - ts - 0.26) / 1.3, 0, 1)
        for sg in (1, -1):
            b = M.bone(f"half{k}{'ab'[sg < 0]}", rk, tuple(at)); hs = h * (1.0 if (sg > 0) == (k % 2 == 0) else r.uniform(0.66, 0.84)); g = w / 2 * r.uniform(0.85, 1.1)
            for (y0, y1, wide, deep, tw, in_) in ((-0.16, 0.66, 1.0, 1.10, 7, 0.0), (-0.10, 0.98, 0.78, 0.62, 13, 0.07), (0.0, 0.80, 0.90, 0.50, 24, 0.14)):      # (stacked, each turned in the plane it broke along, so that that plane stays one)
                R_ = about(tan, r.uniform(-tw, tw)); X = tan * sg; stone(M, b, at + ax * h * 0 + ax * hs * (y0 + y1) / 2 + X * (g * wide / 2 + in_) + fw * w * r.uniform(-0.22, 0.22), (g * wide, hs * (y1 - y0) * 1.06, w * deep), np.stack([X, R_ @ ax, np.cross(X, R_ @ ax)], 1), r, broke=(-X,))
            R_ = about(ax, r.uniform(-30, 30)) @ about(fw, sg * r.uniform(12, 26)); stone(M, b, at + ax * hs * 0.20 + tan * sg * g * 0.92 + fw * w * r.uniform(-0.25, 0.25), (g * 0.8, hs * r.uniform(0.46, 0.66), w * 0.75), np.stack([R_ @ (tan * sg), R_ @ ax, np.cross(R_ @ (tan * sg), R_ @ ax)], 1), r)
            if w > 2.4: stone(M, b, at + ax * hs * r.uniform(0.35, 0.55) - tan * sg * 0.02 + fw * w * 0.22 * sg, (0.5, hs * 0.22, w * 0.24), np.stack([tan * sg, about(tan, 38) @ ax, np.cross(tan * sg, about(tan, 38) @ ax)], 1), r, broke=(tan, -tan, ax, fw, -fw))      # (a tooth of the break)
            ang = r.uniform(9, 17) * s_ + r.uniform(3, 8) * late ** 2; sgn = 1 if (about(fw, 10) @ ax) @ (tan * sg) > 0 else -1; A[b] = {"rotation": turns(fw, sgn * ang), "position": shift(s_[:, None] * (tan * sg)[None] * 0.16 * w - UP[None] * (0.25 * late[:, None]))}
        cap = at + ax * h * 1.02; b = M.bone(f"cap{k}", rk, tuple(cap)); z = w * 0.36; stone(M, b, cap, (z, z * 0.8, z * 0.9), about(fw, r.uniform(-30, 30)) @ np.stack([tan, ax, np.cross(tan, ax)], 1), r, broke=(-ax,)); A[b] = fly(T, cap, tan * r.uniform(-3, 3) + out * r.uniform(1.5, 4) + UP * r.uniform(4, 7), ts + 0.10, r)
        for q in range(4): st = at + ax * h * r.uniform(0.4, 0.95) + tan * r.uniform(-.3, .3); b = M.bone(f"chip{k}_{q}", rk, tuple(st)); z = r.uniform(0.22, 0.55); stone(M, b, st, (z, z * r.uniform(0.5, 0.9), z * r.uniform(0.6, 1.2)), about(unit(V(1, 1, r.random())), r.uniform(0, 90)), r, broke=(UP, out)); A[b] = fly(T, st, fw * r.uniform(3, 8) * r.choice((1, -1)) + UP * r.uniform(4, 10) + tan * r.uniform(-3, 3), ts + (0.0, 0.08, 0.17, 0.18)[q], r); A[b]["scale"] = np.repeat((T >= ts - 0.01).astype(float)[:, None], 3, 1)
    # ---- the crack: black, and its two edges heaved up in broken rock, running away from the paw
    J = 30
    for g in range(10):
        sm = (g + 0.5) / 10; b = M.bone(f"crack{g}", "all", tuple(crack_line(sm))); t0 = 0.05 + 0.40 * sm; q = np.clip((T - t0 + 0.034) / 0.10, 0, 1); A[b] = {"position": shift(np.stack([0 * T, heave(t0, 2.4, 0.30), 0 * T], 1))}
        fl = M.bone(f"pit{g}", "all", tuple(crack_line(sm))); A[fl] = {"scale": np.stack([0.02 + 0.98 * q, 0 * T + 1, 0 * T + 1], 1) * (T >= t0 - 0.034)[:, None]}
        for j in range(3 * g, 3 * g + 3):
            s0, s1 = j / J, (j + 1) / J; p, c = crack_line(s0), crack_line(s1); wa, wc = crack_wide(s0) / 2, crack_wide(s1) / 2; X = V(1, 0, 0); M.plate(fl, [p - X * (wa + .3) + UP * 0.10, p + X * (wa + .3) + UP * 0.10, c + X * (wc + .3) + UP * 0.10, c - X * (wc + .3) + UP * 0.10], PIT(r), thick=0.02, lap=1.04)
            if j < 2: continue
            for sd in (1, -1):
                al = unit(c - p); o_ = np.cross(UP, al); o_ = o_ if o_[0] * sd > 0 else -o_; tl = about(al, r.uniform(14, 42)); tl = tl if (tl @ UP) @ o_ > 0 else tl.T; k_ = (0.55 + 0.45 * wa) * r.uniform(0.8, 1.25); y_ = tl @ UP; mid = (p + c) / 2 + o_ * ((wa + wc) / 2 + 0.55 * k_) + UP * 0.32 * k_; al_ = about(UP, r.uniform(-14, 14)) @ al; stone(M, b, mid, (np.linalg.norm(c - p) * r.uniform(0.85, 1.15), 1.25 * k_, 1.35 * k_), frame(al_, y_), r, broke=(-(tl @ o_), -o_))
                if r.random() < 0.5: z = k_ * r.uniform(0.45, 0.7); stone(M, b, mid + o_ * 1.05 * k_ + al * r.uniform(-.5, .5) - UP * 0.1, (z * 1.3, z, z), about(unit(V(r.random(), 1, r.random())), r.uniform(0, 80)), r)
    # ---- and what the blow itself throws
    for k in range(30):
        a, el = r.uniform(0, TAU), r.uniform(0.55, 1.2); d = V(math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)); st = V(math.cos(a) * r.uniform(3, 6), 0.3, math.sin(a) * r.uniform(3, 6)); z = r.uniform(0.25, 0.95); b = M.bone(f"clod{k}", "all", tuple(st)); stone(M, b, st, (z, z * r.uniform(0.55, 1), z * r.uniform(0.6, 1.3)), about(unit(V(1, r.random(), r.random())), r.uniform(0, 90)), r, broke=(UP,) if k % 2 else (d,)); A[b] = fly(T, st, d * r.uniform(11, 21), 0.0, r)
    return M, T, A
MODELS = {"blow_night": (night, night_picture), "blow_ground": (ground, ground_picture)}
def pose(T, A, t):
    i = min(len(T) - 1, int(round(t / T[1]))); o = {}
    for b, c in A.items():
        if "rotation" in c: o[b] = tuple(c["rotation"][i])
        if "scale" in c: o[("scale", b)] = np.where(np.abs(c["scale"][i]) < 1e-4, 1e-4, c["scale"][i])
        if "position" in c: o[("position", b)] = c["position"][i]
    return o

# ---------------------------------------------------------------- into the packs
WEAR = (2.75, 3.40)                                                     # (s after the blow: the stone goes to dust, from its edges in)
def dust(tex, n=5):
    """The picture with more and more of it gone: grain by grain, whole flakes at a time."""
    y, x = np.mgrid[0:TH, 0:TW].astype(float); g = np.clip(0.5 + (fbm(x * 0.055, y * 0.055, 21, 3) - 0.5) * 1.9, 0, 1) * 0.72 + 0.28 * noise(np.floor(x / 4), np.floor(y / 4), 22); lo, hi = np.percentile(g, [1, 99]); g = (g - lo) / (hi - lo); o = []
    for k in range(n): t = tex.copy(); t[g < (k + 0.6) / n, 3] = 0; o.append(t)
    return o
def turned_about(tex, plain=False):
    """As it is for the instant of the blow: what was ink is paper, what was paper is ink."""
    o = tex.copy(); c = tex[..., :3].astype(float); l = c @ [.3, .59, .11]; gold = (c[..., 0] > 150) & (c[..., 2] < c[..., 0] - 70); o[..., :3] = np.clip(np.array(PAPER) - 0.55 * c, 0, 255) if plain else np.where(((l > 118) & ~gold)[..., None], np.where((l > 215)[..., None], BLACK, INK), PAPER); return o
def tracks(T, A):
    """The keys: no more of them than the eye needs (there are two hundred bones)."""
    from beastmove import track, unwrap; o = {}
    for b, c in A.items():
        q = o.setdefault(b, {})
        if "rotation" in c: q["rotation"] = track(T, unwrap(c["rotation"]), 1.2, 1)
        if "position" in c: q["position"] = track(T, np.asarray(c["position"]) * [-1, 1, 1], 0.22, 2)
        if "scale" in c: q["scale"] = track(T, np.maximum(c["scale"], 0.0001), 0.01, 4)
    return o
def store(rp, bp, name, tex, geo, bones, length, life, skin, names):
    """The files of one of these: its pictures (the first, `default`; the rest t1, t2...), what it is made of, its moves; `skin`: which picture, by its age."""
    J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); save = lambda o, *p, **k: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, **k); tight = dict(separators=(",", ":"))
    for k, t in enumerate(tex): Image.fromarray(t).save(os.path.join(rp, "textures", "entity", f"bw_{name}{f'_t{k}' if k else ''}.png"), optimize=True)
    save(geo, rp, "models", "entity", f"bw_{name}.geo.json", **tight); save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": {"animation_length": round(float(length), 3), "loop": "hold_on_last_frame", "bones": bones}}}, rp, "animations", f"bw_{name}.animation.json", **tight)
    e = json.loads(json.dumps(J(rp, "entity", "bw_flow_river.entity.json")).replace("flow_river", name)); d = e["minecraft:client_entity"]["description"]; key = lambda k: f"t{k}" if k else "default"; d["textures"] = {key(k): f"textures/entity/bw_{name}{f'_t{k}' if k else ''}" for k in range(len(tex))}
    d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x] + [f"variable.skin = {skin};"]; d["render_controllers"] = [f"controller.render.bw.{name}"]; save(e, rp, "entity", f"bw_{name}.entity.json", indent=1)
    save({"format_version": "1.8.0", "render_controllers": {f"controller.render.bw.{name}": {"arrays": {"textures": {"Array.skin": [f"Texture.{key(k)}" for k in range(len(tex))]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.skin[variable.skin]"], "ignore_lighting": True}}}, rp, "render_controllers", f"bw_{name}.render_controllers.json", indent=1)
    b = json.loads(json.dumps(J(bp, "entities", "flow_river.json")).replace("flow_river", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = round(life + 0.3, 2); save(b, bp, "entities", f"{name}.json", indent=1)
    for l, w in zip(("en_US", "ko_KR"), names):
        f = os.path.join(rp, "texts", l + ".lang"); t = open(f, encoding="utf-8").read()
        if f"entity.bw:{name}.name=" not in t: open(f, "w", encoding="utf-8").write(t.rstrip("\n") + f"\nentity.bw:{name}.name={w}\n")
def write(rp, bp):
    q = "query.life_time"
    for name, (make, paint) in MODELS.items():
        M, T, A = make(); tex = paint(); M.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **M.B}; [b.__setitem__("parent", "facing") for n, b in M.B.items() if b["parent"] is None and n != "facing"]; K.TW, K.TH = TW, TH; bones = tracks(T, A); bones["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}
        if name == "blow_night": K.TW, K.TH = NS, NS; store(rp, bp, name, night_skins(), M.geo(name, (240, 160)), bones, T[-1], NIGHT["gone"], molang(night_when()), ("The Night of Ink", "먹빛 밤")); K.TW, K.TH = TW, TH
        else: store(rp, bp, name, [tex] + dust(tex), M.geo(name, (120, 60)), bones, T[-1], WEAR[1], f"math.clamp(math.ceil(({q} - {WEAR[0]}) / {(WEAR[1] - WEAR[0]) / 5:.3f}), 0, 5)", ("The Riven Ground", "갈라진 땅"))
        print(name, M.cubes(), "blocks,", len(M.B), "bones,", sum(len(v) if isinstance(v, dict) else 1 for b in bones.values() for v in b.values()), "keys")
if __name__ == "__main__": write(*sys.argv[1:3])
