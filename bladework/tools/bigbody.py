"""The great ones who walk on two legs (보스 새 디자인, 강타): one skeleton for all of them, feet that stay where they are put, and motion told in whole poses.

  skeleton   root body hips spine chest neck head jaw, clav arm fore hand and three jointed fingers and a thumb, thigh shin foot
  pose       a dict of what differs from how it stands: by bp hp sp ch nk hd jw (body, its place, hips, spine, chest, neck, head, jaw), ar al (arm: (forward, out, twist), elbow, wrist, fist), fr fl (foot: ahead, lift, tilt)
  seq        poses at their times -> a Clip; the knees are worked out from where the hips and the feet are
  write      model, picture, clips and the two forms (p1_ p2_) into the Line Age packs"""
import json, math, os
import numpy as np
import bosskit as K
from bosskit import A, Clip, mix, hsh, style

def blotch(w, h, s, n=4):
    r = np.random.default_rng(s); return sum(np.sin(np.arange(w)[None] * a + np.arange(h)[:, None] * b + c) for a, b, c in zip(r.uniform(0.15, 0.6, n), r.uniform(-0.5, 0.5, n), r.uniform(0, 6, n))) / n
@style
def rock(w, h, f, base, seed, g):
    """Broken stone: a few flat facets, a lit edge, cracks between."""
    r = np.random.default_rng(seed); n = max(2, w * h // 55); P = r.uniform(0, 1, (n, 2)) * [w, h]; y, x = np.mgrid[0:h, 0:w]; d = np.stack([np.hypot((x - a) * 1.0, (y - b) * 1.25) for a, b in P]); o = np.sort(d, 0); k = d.argmin(0); v = 0.86 + 0.30 * r.random(n)[k] + 0.05 * hsh(w, h, seed)
    v = np.where(o[1] - o[0] < 0.9, v * 0.70, v); e = np.zeros((h, w)); e[0] = 0.10; e[:, 0] += 0.05; return np.asarray(base, float) * (v + e)[..., None], None
@style
def coal(w, h, f, base, seed, g):
    """Black, glassy, and hot in the seams."""
    r = np.random.default_rng(seed); n = max(2, w * h // 45); P = r.uniform(0, 1, (n, 2)) * [w, h]; y, x = np.mgrid[0:h, 0:w]; d = np.stack([np.hypot(x - a, (y - b) * 1.2) for a, b in P]); o = np.sort(d, 0); k = d.argmin(0); v = 0.75 + 0.55 * r.random(n)[k] ** 2; c = np.asarray(base, float) * v[..., None]; seam = o[1] - o[0]; hot = (blotch(w, h, seed) > 0.05) & (seam < 0.95) & (min(w, h) > 4)
    c[seam < 0.95] *= 0.6; c[hot] = (206, 74, 34); c[hot & (seam < 0.4)] = (246, 148, 66); return c, None
@style
def turf(w, h, f, base, seed, g):
    """Grass on the top, and hanging over the side of the earth under it."""
    n = hsh(w, h, seed); c = np.asarray(base, float) * (0.80 + 0.36 * n + 0.14 * blotch(w, h, seed))[..., None]
    if f < 4: y = np.arange(h)[:, None]; edge = 2 + (hsh(w, 1, seed + 3) * 4); d = A(104, 78, 56) * (0.78 + 0.34 * hsh(w, h, seed + 1))[..., None]; c = np.where((y > edge)[..., None], d, c)
    return c, None
@style
def soil(w, h, f, base, seed, g):
    n = hsh(w, h, seed); c = np.asarray(base, float) * (0.80 + 0.30 * n + 0.12 * blotch(w, h, seed))[..., None]; c[n > 0.94] = A(146, 132, 112); return c, None
@style
def bark(w, h, f, base, seed, g):
    if f >= 4 and min(w, h) > 3: y, x = np.mgrid[0:h, 0:w]; d = np.hypot((x - w / 2 + 0.5) / w, (y - h / 2 + 0.5) / h) * min(w, h); return mix(A(176, 132, 84) * np.ones((h, w, 3)), (122, 82, 50), (np.floor(d) % 2) * 0.7), None
    L = w if w >= h else h; long_ = h >= w; m = (w if long_ else h); r = np.array([K._hash(i, f, seed) for i in range(m)]); v = 0.72 + 0.5 * r; v = v[None].repeat(h, 0) if long_ else v[:, None].repeat(w, 1); return np.asarray(base, float) * (v * (0.88 + 0.2 * hsh(w, h, seed)))[..., None], None
@style
def hide(w, h, f, base, seed, g):
    """Thick skin: light on the swell of it, folds, darker below, and a wart here and there."""
    x = np.linspace(-1, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; v = 1.08 - 0.20 * x ** 2 - 0.22 * y + 0.08 * blotch(w, h, seed) + 0.05 * hsh(w, h, seed); n = np.array([[K._hash(a // 2, b // 2, seed + 4) for a in range(w)] for b in range(h)]); c = np.asarray(base, float) * v[..., None]
    if min(w, h) > 8: c[n > 0.965] = c[n > 0.965] * 0.76; k = (np.abs(((y * h + 1.5 * np.sin(x * 3 + seed)) % 9) - 4) < 0.5) & (np.abs(x) > 0.55); c[k] = c[k] * 0.84
    return c, None
@style
def fur(w, h, f, base, seed, g):
    r = np.array([[K._hash(x, (y + int(3 * K._hash(x, 1, seed))) // 3, seed) for x in range(w)] for y in range(h)]); y = np.linspace(0, 1, h)[:, None]; a = np.full((h, w), 255)
    if f < 4 and h > 5: a[(y > 0.80) & (np.array([K._hash(x, 5, seed) for x in range(w)])[None] < (y - 0.8) * 4)] = 0
    return np.asarray(base, float) * (0.70 + 0.55 * r)[..., None], a
@style
def drumskin(w, h, f, base, seed, g):
    y, x = np.mgrid[0:h, 0:w]; d = np.hypot((x - w / 2 + 0.5) / w, (y - h / 2 + 0.5) / h) * 2; v = 1.05 - 0.18 * d ** 2 + 0.05 * blotch(w, h, seed); return np.asarray(base, float) * v[..., None], None
@style
def iron(w, h, f, base, seed, g):
    """Old plate: a rim of light, rivets, rust running down."""
    n = hsh(w, h, seed); v = 0.90 + 0.10 * n; v[0] += 0.22; v[-1] -= 0.20; v[:, 0] += 0.08; v[:, -1] -= 0.10; c = np.asarray(base, float) * v[..., None]; run = np.array([K._hash(x, 2, seed) for x in range(w)])[None] * np.linspace(0, 1, h)[:, None]; c = mix(c, (124, 72, 46), np.clip(run * 1.3 - 0.45, 0, 0.7))
    if min(w, h) >= 7: [c.__setitem__((b, a), A(166, 160, 158)) for a in (2, w - 3) for b in (2, h - 3)]
    return c, None

@style
def crystal(w, h, f, base, seed, g):
    """Cut faces, each one tone from edge to edge; a line of light where two meet; clouded at the root, clear at the tip."""
    y = np.linspace(g[1], g[0], h)[:, None]; x = np.arange(w)[None] + (np.arange(h)[:, None] * 0.35 * (1 if seed % 2 else -1)); e = (seed % 97) / 97 * w * 0.5 + w * 0.25; k = x < e + h * 0.12; v = np.where(k, 1.16, 0.84) * (0.80 + 0.30 * y) + 0.04 * hsh(w, h, seed); c = np.asarray(base, float) * v[..., None]
    if min(w, h) > 2: c[np.abs(x - e - h * 0.12) < 0.6] = c[np.abs(x - e - h * 0.12) < 0.6] * 1.05 + 34
    c[(y * np.ones_like(x)) < 0.12] *= 0.82; return c, None
@style
def tomb(w, h, f, base, seed, g):
    """Dressed stone, old: tool marks, a sunk border where there is room for one, corners gone dark."""
    n = hsh(w, h, seed); v = 0.93 + 0.08 * n + 0.07 * blotch(w, h, seed); y, x = np.mgrid[0:h, 0:w]; d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    if min(w, h) >= 12: v = np.where(d == 2, v * 0.70, np.where(d == 3, v * 1.12, v))
    v = np.where(d == 0, v * 1.06, v); c = np.asarray(base, float) * v[..., None]; m = blotch(w, h, seed + 7) > 0.42; c[m] = c[m] * A(0.80, 0.86, 0.78); return c, None
@style
def snow(w, h, f, base, seed, g):
    v = 0.95 + 0.05 * hsh(w, h, seed) + 0.05 * blotch(w, h, seed); c = np.asarray(base, float) * v[..., None]
    if f < 4 and h > 3: y = np.linspace(0, 1, h)[:, None]; c = mix(c, (150, 168, 192), 0.55 * y ** 1.5 * np.ones((1, w)))
    return c, None

@style
def glacier(w, h, f, base, seed, g):
    """Old ice: deep in the middle, white where it is cracked through, a hard light on its edges."""
    y, x = np.mgrid[0:h, 0:w]; b = blotch(w, h, seed); v = 0.86 + 0.10 * b + 0.04 * hsh(w, h, seed); c = np.asarray(base, float) * v[..., None]
    for k in range((w * h > 60) + w * h // 420): q = np.random.default_rng(seed + k); a = q.uniform(-1.6, 1.6); d = np.abs((y - q.uniform(0, h)) - a * (x - q.uniform(0, w)) + 1.4 * np.sin(x * 0.9 + k)); m_ = d < 0.40 * (1 + abs(a)); c[m_] = c[m_] * 0.45 + A(226, 238, 244) * 0.55
    if min(w, h) > 3: c[0] = c[0] * 0.4 + A(226, 238, 244) * 0.6; c[:, 0] = c[:, 0] * 0.7 + A(226, 238, 244) * 0.3
    return c, None
@style
def molten(w, h, f, base, seed, g):
    """Rock that runs: bright in the current of it, a dark scum drawn out along it."""
    y, x = np.mgrid[0:h, 0:w]; t = np.sin(y * 0.55 + 2.2 * np.sin(x * 0.5 + seed) + seed) * 0.5 + 0.5 * blotch(w, h, seed); c = np.dstack([np.interp(t, (-0.9, -0.35, 0.1, 0.55, 1), q) for q in ((96, 190, 232, 250, 255), (30, 62, 112, 176, 226), (24, 26, 34, 66, 140))]); return c * (np.asarray(base, float) / 255), None
@style
def gatewood(w, h, f, base, seed, g):
    """Planks set upright, each with its own tone, the gaps between them black."""
    y, x = np.mgrid[0:h, 0:w]; n = 4 if w >= 8 else max(2, w); k = x // n; r = np.array([K._hash(i, 3, seed) for i in range(w // n + 1)]); v = 0.78 + 0.34 * r[k] + 0.10 * np.array([K._hash(i, 9, seed) for i in range(w)])[None] + 0.05 * hsh(w, h, seed); v = np.where((x % n == n - 1) & (w >= 8), v * 0.45, v); return np.asarray(base, float) * v[..., None], None

def rope(R, c, names, ks, delay=0.028, floor=1.2, wob=0.0):
    """A lash, a chain: each link points, a little after the one before it, where the first pointed. ks: (t, (yaw, pitch), ease), as the ground sees it: yaw to its left of straight ahead, pitch up from level. It lies on the ground, never in it."""
    from coil3d import euler
    TT = K.TT; k = Clip(c.L, c.loop); k.key("d", *[(t, (a, b, 0), *e) for t, (a, b), *e in ks]); D = k.C["d"]; n = len(c.T); dt = c.T[1] - c.T[0]; par = R.bones[names[0]]["parent"]; keep = {}; q = par
    while q: keep[q] = R.bones[q]; q = R.bones[q]["parent"]
    P = [A(*R.bones[m]["pivot"]) for m in names]; last = A(*R.bones[names[-1]]["cubes"][-1]["o"]) + A(*R.bones[names[-1]]["cubes"][-1]["s"]) / 2; P.append(last if len(P) < 2 else P[-1] + (P[-1] - P[-2])); full = R.bones; out = np.zeros((n, len(names), 3)); near = [None] * len(names)
    for i in range(n):
        R.bones = keep; M = R.fk(c.pose(c.T[i]) if not c.loop else c.pose(c.T[i] % c.L))[par]; R.bones = full; Q = M[:3, :3]; at = (M @ np.append(TT.flip(P[0]), 1))[:3]
        for j in range(len(names)):
            u = i - j * delay / dt; yaw, pit = D[int(round(u)) % (n - 1) if c.loop else max(0, int(round(u)))][:2]; yaw += wob * math.sin(2 * math.pi * (c.T[i] / c.L) * 2 - j * 0.7) if wob else 0; y_, p_ = math.radians(yaw), math.radians(pit); d = A(math.cos(p_) * math.sin(y_), math.sin(p_), -math.cos(p_) * math.cos(y_)); L = np.linalg.norm(P[j + 1] - P[j])
            if at[1] + d[1] * L < floor: d[1] = max(-1, min(0.6, (floor - at[1]) / L)); h = math.hypot(d[0], d[2]) or 1e-6; w = math.sqrt(max(0, 1 - d[1] ** 2)) / h; d[0] *= w; d[2] *= w
            u0 = TT.flip((P[j + 1] - P[j]) / L); v = Q.T @ TT.flip(d); ax = np.cross(u0, v); s_, c_ = np.linalg.norm(ax), float(u0 @ v)
            if s_ < 1e-5: T = np.eye(3) if c_ > 0 else np.diag([1, -1, -1.0])
            else: ax = ax / s_; X = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); T = np.eye(3) + s_ * X + (1 - c_) * X @ X
            e = euler(T, near[j]); near[j] = e; out[i, j] = e; Q = Q @ T; at = at + Q @ TT.flip(P[j + 1] - P[j])
    for j, m in enumerate(names): c.C[m] = out[:, j]
    return c

def spire(R, b, p, d, L, w, kind="crystal", n=3, bend=(0, 0, 0), twin=True):
    """A crystal: from p toward d to a point, and a lesser one grown out of the side of it."""
    e = A(*K.TT._aim(A(*d))); u = A(*d) / np.linalg.norm(d); k = L / (1 + 0.82 * (n - 1)); n += 1; k = L / (1 + 0.82 * (n - 1)); R.curve(b, p, tuple(e), n, k, w, w * 0.16, bend, kind)
    if twin: v = np.cross(u, A(0.3, 0.2, 1.0)); v = v / np.linalg.norm(v); R.curve(b, tuple(A(*p) + v * w * 0.42), tuple(e + [4, 0, 7]), 2, L * 0.34, w * 0.66, w * 0.30, bend, kind)
def blob(R, b, c, s, kind, rot=None, art=None):
    """A swelling thing out of three boxes, its corners stepped off."""
    c = A(*c); w, h, d = s
    for q in ((w, 0.62 * h, 0.72 * d), (0.72 * w, 0.62 * h, d), (0.82 * w, h, 0.82 * d)): q = A(*q); R.cube(b, tuple(c - q / 2), tuple(q), kind, rot=rot, pivot=tuple(c) if rot else None, art=art)
def round_(R, b, c, r, L, kind, ax="y", n=2):
    """A log or a drum: n boxes turned about one line."""
    c = A(*c); w = 2 * r * math.tan(math.pi / (4 * n)); i = "xyz".index(ax)
    for k in range(n):
        for a in (0, 1):
            q = [2 * r, w, w] if a else [w, 2 * r, 2 * r]; s = [0, 0, 0]; o = [j for j in range(3) if j != i]; s[i] = L; s[o[0]], s[o[1]] = (2 * r, w) if a else (w, 2 * r); rt = [0, 0, 0]; rt[i] = 90 / n * k; R.cube(b, tuple(c - A(*s) / 2), tuple(s), kind, rot=tuple(rt), pivot=tuple(c))

def grow(R, top, k, about, shift=(0, 0, 0)):
    """All that hangs from `top`, k times as large about a point, and moved."""
    a, m = A(*about), A(*shift); f = lambda p: tuple((A(*p) - a) * k + a + m); names = {top}
    for n, b in R.bones.items():
        if b["parent"] in names: names.add(n)
    for n in names:
        b = R.bones[n]; b["pivot"] = f(b["pivot"])
        for c in b["cubes"]:
            c["o"] = f(c["o"]); c["s"] = tuple(v * k for v in c["s"])
            if c["pivot"]: c["pivot"] = f(c["pivot"])
            if c.get("chain"): c["chain"] = (c["chain"][0], f(c["chain"][1]), c["chain"][2])

class Body:
    """hh hip height, lx half the stance, a b thigh and shin, sy sx shoulders, ua fa the arm, cy chest, ny nz neck, hy hz head; st: how it stands (a pose)."""
    def __init__(s, **k): s.__dict__.update(k)
    def bones(s, R, bodies=()):
        b = R.bone; b("root", None, (0, 0, 0)); b("body", "root", (0, s.hh, 0)); b("hips", "body", (0, s.hh, 0)); b("spine", "body", (0, s.hh + 1.5, 0)); b("chest", "spine", (0, s.cy, 0)); b("neck", "chest", (0, s.ny, s.nz)); b("head", "neck", (0, s.hy, s.hz)); b("jaw", "head", (0, s.jy, s.jz))
        for sd, q in (("r", -1), ("l", 1)):
            X = s.sx * q; b(f"clav_{sd}", "chest", (X * 0.35, s.sy, 0)); b(f"arm_{sd}", f"clav_{sd}", (X, s.sy, 0)); b(f"fore_{sd}", f"arm_{sd}", (X, s.sy - s.ua, 0)); b(f"hand_{sd}", f"fore_{sd}", (X, s.sy - s.ua - s.fa, 0)); x = s.lx * q; b(f"thigh_{sd}", "hips", (x, s.hh, 0)); b(f"shin_{sd}", f"thigh_{sd}", (x, s.hh - s.a, 0)); b(f"foot_{sd}", f"shin_{sd}", (x, s.hh - s.a - s.b, 0))
    def fingers(s, R, sd, kind, w=2.2, l=3.0, nail=None, n=3):
        """They hang below the hand, the thumb ahead of them; closed about what is held along z."""
        q = -1 if sd == "r" else 1; X = s.sx * q; y = s.sy - s.ua - s.fa - s.hand
        for i in range(n):
            z = (i - (n - 1) / 2) * w * 1.12; f = R.bone(f"fin{i}_{sd}", f"hand_{sd}", (X + q * w * 0.35, y, z)); R.cube(f, (X + q * w * 0.35 - w / 2, y - l, z - w * 0.48), (w, l + 0.4, w * 0.96), kind); g = R.bone(f"fin{i}b_{sd}", f, (X + q * w * 0.35, y - l, z)); R.cube(g, (X + q * w * 0.35 - w * 0.45, y - 2 * l + 0.3, z - w * 0.44), (w * 0.9, l, w * 0.88), kind)
            if nail: R.cube(g, (X + q * w * 0.35 - w * 0.3, y - 2 * l - 0.7, z - w * 0.3), (w * 0.6, 1.4, w * 0.6), nail)
        t = R.bone(f"thumb_{sd}", f"hand_{sd}", (X - q * w * 0.9, y + 1.6, -w * 0.9)); R.cube(t, (X - q * w * 0.9 - w / 2, y - l * 0.9, -w * 1.4), (w, l + 1.2, w), kind)
    def seq(s, L, *ks, loop=False, late=1.0):
        """ks: (t, pose, ease). What a pose does not name is as it stands. Hips lead, hands and head follow."""
        c = Clip(L, loop); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        for ch, bone, d in (("by", "body", 0), ("bp", "body.p", 0), ("hp", "hips", 0), ("sp", "spine", 0), ("ch", "chest", 0.0), ("nk", "neck", 0.03), ("hd", "head", 0.05), ("jw", "jaw", 0.03)): c.key(bone, *[(t, p[ch], e) for t, p, e in full], late=d * late)
        for sd, q in (("r", -1), ("l", 1)):
            of = lambda f: [(t, f(*p["a" + sd]), e) for t, p, e in full]; c.key(f"clav_{sd}", *of(lambda sh, el, wr, fi: (0, 0, sh[1] * 0.14 * q))); c.key(f"arm_{sd}", *of(lambda sh, el, wr, fi: (sh[0], -q * sh[2], q * sh[1]))); c.key(f"fore_{sd}", *of(lambda sh, el, wr, fi: (-el, 0, 0)), late=0.004 * late); c.key(f"hand_{sd}", *of(lambda sh, el, wr, fi: (wr[0], 0, -q * wr[1])), late=0.008 * late)
            for i in range(3): c.key(f"fin{i}_{sd}", *of(lambda sh, el, wr, fi: ((i - 1) * (1 - fi) * 10, 0, fi * 66 * q)), late=0.05 * late); c.key(f"fin{i}b_{sd}", *of(lambda sh, el, wr, fi: (0, 0, fi * 84 * q)), late=0.06 * late)
            c.key(f"thumb_{sd}", *of(lambda sh, el, wr, fi: (0, 0, -fi * 52 * q)), late=0.05 * late); c.key(f"_f{sd}", *[(t, p["f" + sd], e) for t, p, e in full])
        c._legs = s; return c
    def legs(s, c):
        """Knees from hips and feet."""
        P = c.C["body.p"]
        for sd in "rl":
            F = c.C.pop(f"_f{sd}"); dy = s.hh + P[:, 1] - (s.hh - s.a - s.b) - F[:, 1]; dz = F[:, 0] * -1 - P[:, 2]; d = np.clip(np.hypot(dy, dz), abs(s.a - s.b) + 0.5, s.a + s.b - 0.02); th = np.degrees(np.arctan2(dz, dy)) - np.degrees(np.arccos(np.clip((s.a ** 2 + d ** 2 - s.b ** 2) / (2 * s.a * d), -1, 1))); kn = 180 - np.degrees(np.arccos(np.clip((s.a ** 2 + s.b ** 2 - d ** 2) / (2 * s.a * s.b), -1, 1)))
            H = c.C.get("hips", 0 * P); z = 0 * th; c.C[f"thigh_{sd}"] = np.stack([th - H[:, 0], z - H[:, 1], z - H[:, 2]], 1); c.C[f"shin_{sd}"] = np.stack([kn, z, z], 1); c.C[f"foot_{sd}"] = np.stack([-(th + kn) + F[:, 2], z, z], 1)
        return c
    def ground(s, c, R, held, lie=False):
        """Nothing goes into the ground further than a blow would drive it: the elbow gives, then the wrist; one who has fallen lies on it. held: hand -> what is in it, and how deep that may bite."""
        class Sub: pass
        def rig(names):
            keep = set()
            for n in names:
                while n: keep.add(n); n = R.bones[n]["parent"]
            q = Sub(); q.bones = {n: b for n, b in R.bones.items() if n in keep}; q.fk = lambda p: type(R).fk(q, p); return q
        def low(q, p, names):
            F = q.fk(p); y = 99
            for n in names:
                for cu in R.bones[n]["cubes"]:
                    o, z = A(*cu["o"]), A(*cu["s"]); P = np.array([o + z * [i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
                    y = min(y, (F[n] @ np.concatenate([P * [-1, 1, 1], np.ones((8, 1))], 1).T)[1].min())
            return y
        pose = lambda i: {**{k: tuple(v[i]) for k, v in c.C.items() if not k.endswith(".p") and k[0] != "_"}, "pos": {k[:-2]: tuple(v[i]) for k, v in c.C.items() if k.endswith(".p")}}
        if lie:
            names = [n for n in R.bones if n in ("hips", "spine", "chest", "head") or n.startswith(("thigh", "shin"))]; q = rig(names)
            for i in range(len(c.T)):
                if c.C["body"][i, 0] > 15: c.C["body.p"][i, 1] -= (low(q, pose(i), names) + 2) * min(1, (c.C["body"][i, 0] - 15) / 45)
        for sd, w in held.items():
            w, deep = w
            for j, names, most, sink in ((f"fore_{sd}", [f"hand_{sd}"], 70, 2.5 if w else -0.5), (f"hand_{sd}", w, 90, deep)):
                if not names: continue
                q = rig(names); add = np.zeros(len(c.T)); c.C[j] = c.C[j].copy()
                for i in range(len(c.T)):
                    p = pose(i); best = (low(q, p, names), 0); a = 0
                    while best[0] < sink and a < most:
                        a += 5; v = low(q, {**p, j: tuple(A(*p[j]) - [a, 0, 0])}, names)
                        if v > best[0] + 0.05: best = (v, a)
                        elif v < best[0] - 3: break
                    add[i] = best[1]
                k = np.ones(3) / 3; add = np.convolve(np.pad(add, 1, "edge"), k, "valid"); c.C[j][:, 0] -= add
                if j[0] == "f": c.C[f"hand_{sd}"] = c.C[f"hand_{sd}"].copy(); c.C[f"hand_{sd}"][:, 0] += add * 0.9          # (what it holds goes on pointing where it did)
        return c
    def done(s, c, R, chains, held=None, lie=False):
        if not hasattr(c, "_legs"): return c
        s.legs(c); return (s.ground(c, R, held, lie) if held else c).sway(R, chains)

def mirror(p):
    """The same pose with the other hand."""
    f = lambda v: (v[0], -v[1], -v[2]); q = {k: f(v) if k in ("by", "hp", "sp", "ch", "nk", "hd") else ((-v[0], v[1], v[2]) if k == "bp" else v) for k, v in p.items()}; out = {k: v for k, v in q.items() if k not in ("ar", "al", "fr", "fl")}
    for a, b in (("ar", "al"), ("al", "ar"), ("fr", "fl"), ("fl", "fr")):
        if a in p: out[b] = p[a]
    return out

def fit(s, R, idle, k):
    """The bar of its health: above the top of it, and as wide as it always was."""
    import re, tempfile, geoview as G
    with tempfile.TemporaryDirectory() as t: g = R.build("geometry.x", t + "/x.png")["minecraft:geometry"][0]
    p = dict(idle.pose(0)); pos = p.pop("pos", {}); top = G.quads(g, p, pos, [b for b in R.bones if b.startswith(("p2_", "p3_"))])[0][..., 1].max(); t = " ".join(s["initialize"]); hy, hw = (float(re.search(r"%s = ([\d.]+)" % v, t)[1]) for v in ("rpg_hpy", "rpg_hpw")); s["initialize"] = [re.sub(r"rpg_hpy = [\d.]+", f"rpg_hpy = {top + 5:.2f}", re.sub(r"rpg_hpw = [\d.]+", f"rpg_hpw = {hw * k:.3f}", x)) for x in s["initialize"]]; print("  bar", hy, "->", round(top + 5, 1), "width", hw)
def write(rp, bp, key, R, clips, hold, box, change=1.45, forms=None, tol=1.5, scale=None, third=None, bag=None):
    """clips: name -> Clip, ready. forms: a looping clip added on top once it has changed (rpg:phase 1); change: how many seconds into 'enrage' it does. bag: a bone that is all there is to see of it while it does 'hide'."""
    save = lambda o, *p: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); an = {}
    pic = load(rp, "entity", key + ".entity.json")["minecraft:client_entity"]["description"]["textures"]["default"]
    save(R.build("geometry.rpg." + key, os.path.join(rp, *pic.split("/")) + ".png", (15, 11)), rp, "models", "entity", key + ".geo.json"); allc = {**clips, **({"changed": forms} if forms else {})}
    for n, c in allc.items():
        j = c.json(tol)
        if "bones" in j: j["bones"] = {b: v for b, v in j["bones"].items() if b in {x[0] if isinstance(x, (tuple, list)) else x["name"] if isinstance(x, dict) else x for x in R.bones}}
        if n in hold: j["loop"] = "hold_on_last_frame"
        an[f"animation.rpg.{key}.{n}"] = j
    save({"format_version": "1.8.0", "animations": an}, rp, "animations", key + ".animation.json"); e = load(rp, "entity", key + ".entity.json"); d = e["minecraft:client_entity"]["description"]; bar = d["animations"]["rpg_hpbar"]; ctl = f"controller.animation.rpg.{key}."
    d["animations"] = {**{n: f"animation.rpg.{key}.{n}" for n in allc}, "act": ctl + "act", **({"form": ctl + "form"} if forms else {}), "rpg_hpbar": bar}; s = d["scripts"]; was = float(s["scale"]); s["scale"] = str(scale or was); fit(s, R, clips["idle"], was / (scale or was)); s["animate"] = ["act"] + (["form"] if forms else []) + ["rpg_hpbar"]; ph = "query.property('rpg:phase')"
    s["initialize"] = s.get("initialize", []) + [f"variable.broken = {ph} >= 1 ? 9 : 0;"] + ([f"variable.third = {ph} >= 2 ? 9 : 0;"] if third else []); s["pre_animation"] = s.get("pre_animation", []) + [f"variable.broken = {ph} >= 1 ? variable.broken + math.min(query.delta_time, 0.1) : 0;"] + ([f"variable.third = {ph} >= 2 ? variable.third + math.min(query.delta_time, 0.1) : 0;"] if third else [])
    d["render_controllers"] = [f"controller.render.rpg.{key}"] + [x for x in d["render_controllers"] if x not in ("controller.render.rpg_dboss", "controller.render.default")]; assert all(x.endswith(("rpg." + key, "hpbar")) for x in d["render_controllers"]), d["render_controllers"]; hid = "query.property('rpg:attack_state') == 'hide'"; d["render_controllers"] = [{x: f"!({hid})"} if bag and x.endswith("hpbar") else x for x in d["render_controllers"]]; save(e, rp, "entity", key + ".entity.json")
    save({"format_version": "1.8.0", "render_controllers": {f"controller.render.rpg.{key}": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "part_visibility": [{"*": f"!({hid})" if bag else True}, {"p1_*": f"variable.broken < {change}" + (f" && !({hid})" if bag else "")}, {"p2_*": f"variable.broken >= {change}" + (f" && !({hid})" if bag else "")}] + ([{bag: hid}] if bag else []) + ([{"p3_*": f"variable.third >= {third}"}] if third else [])}}}, rp, "render_controllers", key + ".render_controllers.json")
    P = "query.property('rpg:attack_state')"; acts = [n for n in clips if n not in ("idle", "walk", "death")]; off = f"{P} == 'idle'"; go = lambda o: [{"dead": "!query.is_alive"}] + [{n: f"{P} == '{n}'"} for n in acts if n != o]
    st = {"idle": {"animations": ["idle"], "blend_transition": 0.22, "transitions": go(0) + [{"walk": "query.modified_move_speed > 0.05"}]}, "walk": {"animations": ["walk"], "blend_transition": 0.22, "transitions": go(0) + [{"idle": "query.modified_move_speed <= 0.05"}]}, "dead": {"animations": ["death"]}, **{n: {"animations": [n], "blend_transition": 0.12, "transitions": [{"dead": "!query.is_alive"}, {"idle": off}] + go(n)[1:]} for n in acts}}
    ac = {ctl + "act": {"initial_state": "idle", "states": st}}
    if forms: ac[ctl + "form"] = {"initial_state": "whole", "states": {"whole": {"transitions": [{"changed": f"variable.broken >= {change}"}], "blend_transition": 0.3}, "changed": {"animations": ["changed"], "blend_transition": 0.2, "transitions": [{"whole": f"variable.broken < {change}"}]}}}
    save({"format_version": "1.10.0", "animation_controllers": ac}, rp, "animation_controllers", key + ".animation_controllers.json")
    b = load(bp, "entities", key + ".json"); q = b["minecraft:entity"]; q["description"]["properties"]["rpg:attack_state"]["values"] = ["idle"] + acts; q["description"]["properties"].setdefault("rpg:phase", {"type": "int", "range": [0, 1], "default": 0, "client_sync": True}); q["description"]["properties"]["rpg:phase"]["range"] = [0, 2 if third else 1]; assert len(acts) < 16, acts; q["components"]["minecraft:collision_box"] = {"width": box[0], "height": box[1]}; save(b, bp, "entities", key + ".json"); return len(R.bones), R.count, len(allc)
