"""What every boss of the Line Age is made over with (보스 새 디자인; docs/arcania/boss_redesign.md): the giants' own way of building (tools/titans.py) and, on top of it,

  Art       a cube may wear a picture of its own (a face, the relief of a bell, an embroidered hem) in place of a painted stuff
  stuffs    hair, silk, skin, old bronze, straw rope, paper
  chains    long things in many joints, and how they trail: every joint follows the one before it, late, on a spring (Sway)
  Clip      motion told in a few poses and laid down thirty times a second, the parts further out starting and stopping after what carries them"""
import json, math, random
import numpy as np
from PIL import Image
import titans as TT
from titans import patches, FACE_LIT, _hash
import beastmove as BM
TT.GLOWS |= {"glow", "hot", "core"}
A = lambda *v: np.array(v, float)
STYLES = {}
NO_EDGE = {"hair", "paper", "skin", "sheer"}      # (stuffs that show no dark line where one piece runs into another)
def style(f): STYLES[f.__name__] = f; return f
def mix(a, b, k): return np.asarray(a, float) * (1 - np.asarray(k)[..., None]) + np.asarray(b, float) * np.asarray(k)[..., None]
def hsh(w, h, s): return np.array([[_hash(x, y, s) for x in range(w)] for y in range(h)])

@style
def hair(w, h, f, base, seed, g):
    """Locks running down, each its own tone, a sheen across them, thinning to nothing at the tip."""
    r = np.array([_hash(x, f, seed) for x in range(w)]); y = np.linspace(g[0], g[1], h)[:, None]; v = 0.72 + 0.55 * r[None] ** 2 + 0.30 * np.exp(-((y - 0.22) / 0.10) ** 2) * (r[None] > 0.35); c = np.asarray(base, float) * v[..., None] + A(6, 8, 16) * (v[..., None] - 0.7).clip(0) * 2; c = c * (0.74 if f >= 4 else 1)
    a = np.full((h, w), 255); a[(y > 0.86) & (np.array([[_hash(x, yy, seed) for x in range(w)] for yy in range(h)]) < (y - 0.86) * 5)] = 0; return c, a
@style
def sheer(w, h, f, base, seed, g):
    """Fine cloth over a leg: the light down the middle of it, darker where it turns away."""
    x = np.linspace(-1, 1, w)[None]; y = np.linspace(g[0], g[1], h)[:, None]; k = np.exp(-((x + 0.15) / 0.42) ** 2) * 0.95; return mix(np.asarray(base, float) * (0.80 * np.ones((h, w))[..., None]), np.asarray(base, float) * 1.12 + 26, k * 0.62), None
@style
def silk(w, h, f, base, seed, g):
    """Folds: soft light and dark running down, and darker toward the hem."""
    x = np.arange(w)[None]; y = np.linspace(g[0], g[1], h)[:, None]; v = 0.94 + 0.13 * np.sin(x * 1.05 + seed % 7 + y * 1.2) + 0.05 * np.sin(x * 2.3 + seed % 5) - 0.24 * y + 0.03 * hsh(w, h, seed); return np.asarray(base, float) * v[..., None] + A(8, 0, 12) * (0.9 - v).clip(0)[..., None] * 3, None
@style
def skin(w, h, f, base, seed, g):
    x = np.abs(np.linspace(-1, 1, w))[None]; y = np.linspace(0, 1, h)[:, None]; v = 1.04 - 0.14 * x ** 2 - 0.12 * y; return mix(np.asarray(base, float) * v[..., None], (120, 104, 128), 0.25 * (x ** 3 * np.ones_like(y))), None
@style
def bronze(w, h, f, base, seed, g):
    y = np.linspace(g[0], g[1], h)[:, None]; n = hsh(w, h, seed); n2 = np.array([[_hash(x // 2, yy // 3, seed + 5) for x in range(w)] for yy in range(h)]); v = 0.95 + 0.10 * n - 0.20 * y; c = np.asarray(base, float) * v[..., None]; c = mix(c, (92, 142, 124), (n2 > 0.66) * (0.35 + 0.45 * n2)); c[0] *= 1.22; c[-1] *= 0.74; return c, None
@style
def rope(w, h, f, base, seed, g):
    x, y = np.meshgrid(np.arange(w), np.arange(h)); v = np.array([0.68, 0.95, 1.14, 1.0])[(x + y) % 4]; return np.asarray(base, float) * (v * (0.95 + 0.1 * hsh(w, h, seed)))[..., None], None
@style
def paper(w, h, f, base, seed, g):
    y = np.linspace(0, 1, h)[:, None]; v = 1.02 - 0.10 * y + 0.04 * hsh(w, h, seed); c = np.asarray(base, float) * v[..., None]
    if f in (1, 3) and w >= 3:                                                            # (strokes of vermilion that are no letter of any tongue)
        m = np.array([[_hash(x, yy, seed + 9) < 0.52 and 0 < x < w - 1 and 0 < yy < h - 1 for x in range(w)] for yy in range(h)]); c[m] = (150, 40, 34)
    return c, None

class Rig(TT.Rig):
    def __init__(s, name, tex, pal, density=2): super().__init__(name, tex, pal, density); s.dy = 0.0      # (dy: how much higher all that follows is set)
    def bone(s, n, parent, pivot, bind=(0, 0, 0)): return super().bone(n, parent, (pivot[0], pivot[1] + s.dy, pivot[2]), bind)
    def cube(s, bone, origin, size, kind, rot=None, pivot=None, inflate=0.0, grad=None, art=None, den=None):
        up = lambda p: (p[0], p[1] + s.dy, p[2]); super().cube(bone, up(origin), tuple(size), kind, None if rot is None else tuple(rot), None if pivot is None else up(pivot), inflate, grad); s.bones[bone]["cubes"][-1].update(art=art, den=den)      # (den: a picture finer than the rest, for a face)
    def build(s, ident, path, bounds=(12, 10)):
        old = TT.paint; n = [0]; items = [c for b in s.bones.values() for c in b["cubes"]]
        def paint(img, cx, cy, sx, sy, sz, kind, pal, rnd, ao=None, grad=None, res=1):
            base, st = pal[kind][:2]; f_ = STYLES.get(st)
            if not f_: return old(img, cx, cy, sx, sy, sz, kind, pal, rnd, ao=ao, grad=grad, res=res)
            seed = rnd.randrange(1 << 20); g = grad or (0, 1)
            for f, (fx, fy, fw, fh) in enumerate(patches(sx, sy, sz)):
                c, a = f_(fw, fh, f, base, seed, g if f < 4 else (g[0], g[0] + 0.01)); c = c * FACE_LIT[f]
                if ao is not None and st not in NO_EDGE:
                    for o_, sl in zip(ao[f], ((slice(None), slice(0, 1)), (slice(None), slice(-1, None)), (slice(0, 1), slice(None)), (slice(-1, None), slice(None)))):
                        if o_ and min(fw, fh) >= 3: c[sl] = c[sl] * 0.72
                q = np.dstack([c.clip(0, 255), np.full((fh, fw), 255) if a is None else a]).astype(np.uint8); img.paste(Image.fromarray(q, "RGBA"), (cx + fx, cy + fy))
        TT.paint = paint
        try: out = super().build(ident, path, bounds)
        finally: TT.paint = old
        img = s.atlas
        for c in items:
            if not c.get("art"): continue
            u, v = c["uv"]
            for f, (fx, fy, fw, fh) in enumerate(patches(*c["px"])):
                q = c["art"](f, fw, fh)
                if q is None: continue
                q = np.asarray(q, float); q = np.dstack([q, np.full(q.shape[:2], 255)]) if q.shape[2] == 3 else q; img.paste(Image.fromarray(q.clip(0, 255).astype(np.uint8), "RGBA"), (u + fx, v + fy))
        img.save(path); g = out["minecraft:geometry"][0]
        for b in g["bones"]:                                                               # (one measure of texel everywhere: a face each)
            for c in b.get("cubes", []): c.pop("mirror", None)
        s.geo = g; return out
    def tail(s, names, parent, p, d, lens, w, t, kind, wide=(1, 0, 0), rest=None, g=(0, 1), over=0.35, art=None):
        """A chain hanging from p along d: one bone a length. w, t: (at the root, at the tip)."""
        p = np.asarray(p, float); par = parent; n = len(lens); L = 0; tot = sum(lens)
        for i, (nm, l) in enumerate(zip(names, lens)):
            r = TT._aim(d if rest is None else rest[i]); b = s.bone(nm, par, p); f0, f1 = L / tot, (L + l) / tot; ww = w[0] + (w[1] - w[0]) * (f0 + f1) / 2; tt = t[0] + (t[1] - t[0]) * (f0 + f1) / 2; ax = TT.axis(r)
            s.spar(b, tuple(p - ax * over * tt), r, l + 2 * over * tt, ww, kind, tt, grad=(g[0] + (g[1] - g[0]) * f1, g[0] + (g[1] - g[0]) * f0)); p = p + ax * l; L += l; par = b
        return p

# ---------------------------------------------------------------- motion
class Clip:
    """keys: channel -> [(t, (x, y, z), ease)...]; a channel is a bone, or a bone and '.p' for its place. After that the trailing chains are let swing."""
    E = {"l": lambda u: u, "io": lambda u: u * u * (3 - 2 * u), "i": lambda u: u ** 3, "o": lambda u: 1 - (1 - u) ** 3, "oo": lambda u: 1 - (1 - u) ** 5, "ob": lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2}
    def __init__(s, L, loop=False, fps=30): s.L, s.loop = L, loop; s.T = np.linspace(0, L, int(round(L * fps)) + 1); s.C = {}
    def key(s, ch, *ks, late=0.0):
        t = s.T - late; t = t % s.L if s.loop else t; o = np.zeros((len(t), 3)); ks = [(a, A(*v), (r or ["io"])[0]) for a, v, *r in ks]
        if ks[0][0] > 0: ks = [(0.0, A(0, 0, 0) if not s.loop else ks[-1][1], "io")] + ks
        o[:] = ks[0][1]
        for (a, v, _), (b, w, e) in zip(ks, ks[1:]): u = np.clip((t - a) / max(1e-6, b - a), 0, 1); m = t >= a; o[m] = v + (w - v) * s.E[e](u[m])[:, None]
        s.C[ch] = s.C.get(ch, 0) + o; return s
    def wave(s, ch, amp, times=1, ph=0.0):
        s.C[ch] = s.C.get(ch, 0) + np.sin(2 * math.pi * (s.T[:, None] / s.L * times - np.asarray(ph, float))) * A(*amp); return s
    def sway(s, R, chains, k=70.0, damp=7.0, gain=0.8, down=0.45, most=34):
        """Each chain (names, root first) lags behind what it hangs from: the turning of its parent, undone in part and let swing back."""
        dt = s.T[1] - s.T[0]; n = len(s.T); poses = [{c: tuple(v[i]) for c, v in s.C.items() if not c.endswith(".p")} for i in range(n)]
        for i in range(n): poses[i]["pos"] = {c[:-2]: tuple(v[i]) for c, v in s.C.items() if c.endswith(".p")}
        F = [R.fk(p) for p in poses]
        for ch in chains:
            par = R.bones[ch[0]]["parent"]; root = np.append(TT.flip(R.bones[ch[0]]["pivot"]), 1); P = np.array([(f[par] @ root)[:3] for f in F]); M = np.array([f[par][:3, :3] for f in F]); reps = 2 if s.loop else 1; q = np.zeros(3); v = np.zeros(3); out = np.zeros((n, len(ch), 3)); hist = []
            acc = np.gradient(np.gradient(P, dt, axis=0), dt, axis=0) if n > 3 else np.zeros_like(P); acc = np.clip(acc, -420, 420)
            for _ in range(reps):
                hist = []
                for i in range(n):
                    g = M[i].T @ (A(0, -1, 0) * 1.0 - acc[i] / 900); g = g / max(1e-6, np.linalg.norm(g)); aim = A(math.degrees(math.atan2(-g[2], -g[1])), 0, math.degrees(math.atan2(g[0], -g[1]))) * down * [-1, 0, 1]      # (which way is down, as what it hangs from sees it)
                    aim = np.clip(aim, -most * 2, most * 2); v += (k * (aim - q) - damp * v) * dt; q = q + v * dt; hist.append(q.copy())
            H = np.array(hist)
            for j, nm in enumerate(ch):
                late = int(round(j * 0.055 / dt)); idx = (np.arange(n) - late); idx = idx % (n - 1) if s.loop else idx.clip(0); X = H[idx]; prev = H[(idx - 3) % (n - 1)] if s.loop else H[(idx - 3).clip(0)]
                s.C[nm] = s.C.get(nm, 0) + np.clip((X * (0.42 if j == 0 else 0.20) + (X - prev) * gain * (0.4 + 0.5 * j)), -most, most)
        return s
    def pose(s, t):
        i = int(round((t % s.L if s.loop else min(t, s.L)) / (s.T[1] - s.T[0]))); p = {c: tuple(v[min(i, len(s.T) - 1)]) for c, v in s.C.items() if not c.endswith(".p")}; p["pos"] = {c[:-2]: tuple(v[min(i, len(s.T) - 1)]) for c, v in s.C.items() if c.endswith(".p")}; return p
    def json(s, tol=0.25):
        B = {}
        for c, v in s.C.items():
            if c.endswith(".p"): B.setdefault(c[:-2], {})["position"] = BM.track(s.T, v, 0.03)
            else: B.setdefault(c, {})["rotation"] = BM.track(s.T, v, tol)
        return {"loop": True if s.loop else False, "animation_length": round(s.L, 3), "bones": B}
