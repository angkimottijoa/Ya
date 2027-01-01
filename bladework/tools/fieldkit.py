"""What the plain beasts and men of the field are made over with (일반 몹 새 디자인): the bosses' own way of building (tools/bosskit.py), cut to a small size.

  stuffs   pelt, plume, chitin, jelly, scales, leather, linen, mail, steel, wood, flesh
  faces    a head's front painted by hand: sockets, brow, eyes, the line of the mouth
  Man      whatever walks on two legs:   root body(hip) head arm_*(shoulder) arm_*_jt(elbow) leg_* leg_*_jt weapon shield tail wing_*
  Beast    whatever walks on four:       root body head leg_fl.. leg_fl_jt.. tail
  Bug      whatever walks on six or eight: root body head leg_l1.. leg_l1_jt.. tail claw_*
  write    puts model and picture in place of the old ones, under the old names, so every motion that is already there still fits

Units are the game's: a man is 32 high, looks to -z, his left is +x."""
import json, math, os
import numpy as np
from PIL import Image
import bosskit as K
from bosskit import A, mix, hsh, style
import bigbody as BB
from bigbody import blob, round_, spire

D = 2                                                                                       # texels to a unit
K.NO_EDGE |= {"pelt", "plume", "jelly", "flesh2", "scales"}
def aim(x, y, z): return tuple(K.TT._aim((x, y, z)))
def val(base, v): return np.asarray(base, float) * np.asarray(v)[..., None]
def cool(c, v):
    """What is dark leans to blue, what is light to straw."""
    k = np.asarray(v)[..., None]; return c + A(-4, 0, 14) * (1 - k).clip(0, 0.5) * 1.6 + A(20, 14, 0) * (k - 1).clip(0, 0.4)

@style
def pelt(w, h, f, base, seed, g):
    """Short coat: tufts laid like tiles, each with its own tone and a dark tip."""
    y, x = np.mgrid[0:h, 0:w]; c = x // 2; yy = y + (c % 2) * 2 + (3 * np.array([K._hash(i, 3, seed) for i in range(w // 2 + 1)]))[c].astype(int); n = np.array([[K._hash(x_ // 2, y_ // 4, seed) for x_, y_ in zip(r, q)] for r, q in zip(x, yy)])
    v = 0.88 + 0.26 * n - 0.15 * (yy % 4 == 3) + 0.05 * (yy % 4 == 0) + 0.06 * BB.blotch(w, h, seed); v = v * (1.06 - 0.20 * np.linspace(g[0], g[1], h)[:, None]) if f < 4 else v; return cool(val(base, v), v), None
@style
def plume(w, h, f, base, seed, g):
    """Feathers in rows, a pale edge to each."""
    y, x = np.mgrid[0:h, 0:w]; r = y // 3; xx = x + (r % 2) * 2; n = np.array([[K._hash(a // 4, b, seed) for a, b in zip(p, q)] for p, q in zip(xx, r)]); v = 0.86 + 0.22 * n + np.where(y % 3 == 2, 0.14, 0) - np.where((xx % 4 == 0) | (y % 3 == 0), 0.14, 0); return cool(val(base, v), v), None
@style
def quill(w, h, f, base, seed, g):
    """One long feather, or a row of them lying along: dark between, a lit shaft."""
    L = h >= w; m = w if L else h; p = np.arange(m) % 3; v = np.array([0.74, 1.10, 0.96])[p]; v = (v[None].repeat(h, 0) if L else v[:, None].repeat(w, 1)) * (0.94 + 0.10 * hsh(w, h, seed)); return cool(val(base, v), v), None
@style
def chitin(w, h, f, base, seed, g):
    """A shell: smooth, dark at the edge, one clean light lying across the top of it."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None]; v = 0.98 - 0.16 * x ** 2 - 0.24 * y * (f < 4) + 0.07 * BB.blotch(w, h, seed); s = np.exp(-((y - 0.20 - 0.08 * x) / 0.09) ** 2) * (np.abs(x) < 0.72) * (min(w, h) >= 5); c = cool(val(base, v), v); return mix(c, A(*base) * 0.5 + A(112, 122, 134), s * 0.42), None
@style
def jelly(w, h, f, base, seed, g):
    """Thick water: bright where the light goes through low down, a rim, a few bubbles."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None]; v = 0.80 + 0.26 * y * (f < 4) + 0.10 * (1 - x ** 2) + 0.07 * BB.blotch(w, h, seed); c = val(base, v); c[0] = c[0] * 1.24 + 10; n = np.array([[K._hash(a // 2, b // 2, seed) for a in range(w)] for b in range(h)]); c[n > 0.965] = c[n > 0.965] * 1.18 + 12; return c, None
@style
def scales(w, h, f, base, seed, g):
    y, x = np.mgrid[0:h, 0:w]; r = y // 3; xx = x + (r % 2) * 2; n = np.array([[K._hash(a // 4, b, seed) for a, b in zip(p, q)] for p, q in zip(xx, r)]); v = 0.86 + 0.20 * n + np.where(y % 3 == 0, 0.10, 0) - np.where(y % 3 == 2, 0.13, 0) - np.where(xx % 4 == 3, 0.10, 0); v = v * (1.06 - 0.18 * np.linspace(0, 1, h)[:, None]) if f < 4 else v; return cool(val(base, v), v), None
@style
def leather(w, h, f, base, seed, g):
    """Worn hide: rubbed pale at the edges, a row of stitches where there is room."""
    y = np.linspace(0, 1, h)[:, None]; v = 0.96 + 0.10 * BB.blotch(w, h, seed) + 0.06 * hsh(w, h, seed) - 0.16 * y * (f < 4); v = np.broadcast_to(v, (h, w)).copy(); v[0] += 0.13; v[-1] -= 0.14
    if min(w, h) >= 7: v[2, 1:-1:2] += 0.24; v[2, 2:-1:2] -= 0.14
    return cool(val(base, v), v), None
@style
def linen(w, h, f, base, seed, g):
    """Cloth that has been worn: long soft folds, darker to the hem, the last row torn."""
    x = np.arange(w)[None]; t = np.linspace(g[0], g[1], h)[:, None]; r = np.random.default_rng(seed); a, b = r.uniform(0, 6, 2); v = 0.97 + 0.11 * np.sin(x * 0.85 + a + t * 1.1) + 0.05 * np.sin(x * 2.1 + b) - 0.22 * t * (f < 4) + 0.04 * hsh(w, h, seed); al = np.full((h, w), 255)
    if f < 4 and g[1] > 1.0 and h > 4: al[-1, hsh(w, 1, seed)[0] < 0.5] = 0; al[-2, hsh(w, 1, seed)[0] < 0.2] = 0
    return cool(val(base, v), v), al
@style
def mail(w, h, f, base, seed, g):
    y, x = np.mgrid[0:h, 0:w]; v = np.where((x + y) % 2 == 0, 1.12, 0.72) + 0.10 * BB.blotch(w, h, seed); return val(base, v), None
@style
def steel(w, h, f, base, seed, g):
    """Plate: a bevel, a brushed light running down it, nicks."""
    x = np.linspace(-1, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; v = 0.92 + 0.20 * np.exp(-((x + 0.3) / 0.28) ** 2) - 0.16 * y * (f < 4) + 0.06 * hsh(w, h, seed); v = np.broadcast_to(v, (h, w)).copy()
    if min(w, h) >= 3: v[0] += 0.20; v[:, 0] += 0.07; v[-1] -= 0.20; v[:, -1] -= 0.10
    c = cool(val(base, v), v); c[hsh(w, h, seed + 2) > 0.97] *= 0.74; return c, None
@style
def wood(w, h, f, base, seed, g):
    L = h >= w; m = w if L else h; r = np.array([K._hash(i, f, seed) for i in range(m)]); v = 0.80 + 0.34 * r; v = (v[None].repeat(h, 0) if L else v[:, None].repeat(w, 1)) * (0.92 + 0.13 * hsh(w, h, seed)); return cool(val(base, v), v), None
@style
def flesh2(w, h, f, base, seed, g):
    """Skin of any colour: round, warmer low down, a few marks."""
    x = np.linspace(-1, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; v = 1.05 - 0.15 * x ** 2 - 0.17 * y * (f < 4) + 0.07 * BB.blotch(w, h, seed); c = cool(val(base, v), v); n = hsh(w, h, seed); c[n > 0.975] *= 0.86; return c, None
@style
def lit(w, h, f, base, seed, g):
    """What shines of itself."""
    y, x = np.mgrid[0:h, 0:w]; d = np.maximum(np.abs(x - (w - 1) / 2) / max(1, w / 2), np.abs(y - (h - 1) / 2) / max(1, h / 2)); return mix(A(*base) * 1.0 + 40, A(*base) * 0.80, d), None

# ---------------------------------------------------------------- faces
def face(skin, iris=(60, 44, 30), brow=(46, 32, 24), eye=0.46, wide=0.46, mouth=0.80, glow=False, stubble=None, scar=False, old=False, white=(206, 198, 186), lip=None, size=1):
    """A head's own picture: f = 1 is the front. eye, wide, mouth: where they stand, of the whole."""
    skin, brow = A(*skin), A(*brow)
    def art(f, w, h):
        x = np.linspace(-1, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; v = (1.06 - 0.16 * x ** 2 - 0.18 * y) * (1.0 if f != 5 else 0.7) + 0.03 * hsh(w, h, 5); c = cool(val(skin, v), v) * K.FACE_LIT[f]
        if stubble is not None: k = ((y > 0.66) & ((f != 1) | (np.abs(x) > 0.0))) * (0.32 + 0.30 * hsh(w, h, 9)); c = mix(c, A(*stubble), k * (f < 4))
        if f != 1: return c
        r = int(round(eye * h)); cx = [int(round((w - 1) / 2 - wide * w / 2)), int(round((w - 1) / 2 + wide * w / 2))]
        for s, q in zip((-1, 1), cx):
            a, b = max(0, q - 1 - (s < 0) * 0), min(w, q + 2); c[r - 1:r + 1 + size, a:b] *= 0.58                                         # the socket
            c[r - 1, a:b] = brow * 0.9; c[r - 2, (a if s < 0 else b - 2):(a + 2 if s < 0 else b)] = brow; c[r - 1, (a if s < 0 else b - 1)] = c[r - 1, 0]                    # the brow, heavy toward the nose
            for j in range(size):
                if glow: c[r + j, a:b] = A(*iris) * (1.0 if j == 0 else 0.86); c[r + j, q] = np.minimum(255, A(*iris) * 1.1 + 60)
                else: c[r + j, a:b] = A(*white) * 0.86; c[r + j, q - (s > 0) * 0] = A(*iris); c[r + j, q + s * 0] = A(*iris)
            c[r + size, a:b] *= 0.92
            if old: c[r + size + 1, a:b] *= 0.84; c[max(0, r - 4), 2:-2] *= 0.90
        m = int(round(mouth * h)); m = min(h - 2, m); k = slice(int(w * 0.30), int(math.ceil(w * 0.70))); c[m, k] = (c[m, k] * 0.50 if lip is None else A(*lip)); c[m + 1, k] *= 1.05
        if scar: [c.__setitem__((min(h - 1, r - 3 + i), cx[1] + (i > 3)), skin * 1.0 + A(20, -18, -14)) for i in range(7) if i not in (2, 3)]
        return c
    return art
def eyeball(R, b, c, s, iris="iris", lid=None, out=1):
    """An eye set in the side of a beast's head. c: its middle, out: which way it looks."""
    x = c[0] - out * s * 0.12; R.cube(b, (x - s * 0.3, c[1] - s * 0.42, c[2] - s * 0.42), (s * 0.6, s * 0.84, s * 0.84), "eyeD"); R.cube(b, (x + out * s * 0.12 - s * 0.25, c[1] - s * 0.24, c[2] - s * 0.50), (s * 0.5, s * 0.52, s * 0.66), iris)
    if lid: R.cube(b, (c[0] - s * 0.5, c[1] + s * 0.30, c[2] - s * 0.75), (s, s * 0.42, s * 1.5), lid, rot=(0, 0, -12 * out), pivot=c)

BASE = {"eyeD": ((22, 18, 20), "flesh2"), "iris": ((196, 148, 52), "lit"), "tooth": ((206, 196, 168), "bone"), "claw": ((66, 58, 54), "thorn"), "steel": ((134, 138, 146), "steel"), "iron": ((92, 92, 98), "iron"), "brass": ((156, 120, 62), "bronze"), "gold": ((178, 138, 62), "trim"),
        "wood": ((106, 76, 50), "wood"), "woodD": ((74, 52, 36), "wood"), "strap": ((92, 62, 42), "leather"), "strapD": ((62, 42, 32), "leather"), "cord": ((150, 126, 86), "rope"), "blade": ((150, 156, 166), "blade"), "boot": ((60, 44, 36), "leather"), "sole": ((40, 30, 26), "leather")}

class Body(K.Rig):
    """The common part: a picture no larger than it has to be, and the old bones that bear nothing."""
    fit = 1.0
    need = ("tail", "wing_l", "wing_r")
    def __init__(s, pal): super().__init__("m", 512, {**BASE, **pal}, D); s.bone("root", None, (0, 0, 0)); s.ref = None
    def box(s, b, c, size, kind, rot=None, pivot=None, art=None, grad=None, den=None): s.cube(b, tuple(A(*c) - A(*size) / 2), size, kind, rot=rot, pivot=(c if pivot is None else pivot) if rot else None, art=art, grad=grad, den=den)
    def soft(s, b, c, size, kind, rot=None, pivot=None, art=None):
        """Two boxes crossed: a thing with its upright edges taken off."""
        w, h, d = size; s.box(b, c, (w, h, d * 0.72), kind, rot, pivot); s.box(b, c, (w * 0.74, h * 0.98, d), kind, rot, pivot, art)
    def lock(s, b, p, d, L, w0, w1, kind, bend=(0, 0, 0), n=2, t=None): s.curve(b, p, aim(*d), n, L / (1 + 0.82 * (n - 1)), w0, w1, bend, kind, None if t is None else t, None if t is None else t * 0.7)
    def strip(s, b, p, d, lens, w, t, kind, name, n=None):
        """Cloth or a tail in joints, each its own bone; they only stand as they are laid."""
        return s.tail([f"{name}_{i}" for i in range(len(lens))], b, p, d, lens, w, t, kind)
    def done(s):
        for n in s.need:
            if n not in s.bones: s.bone(n, "body", s.bones["body"]["pivot"])
        return s

class Man(Body):
    need = ("tail", "wing_l", "wing_r")
    def __init__(s, pal, hip=12.0, hx=2.1, sh=22.0, sx=5.6, arm=(5.4, 5.0), neck=24.0, nz=-0.4, lean=0.0):
        super().__init__(pal); s.hip, s.hx, s.sh, s.sx, s.arm, s.neck, s.nz = hip, hx, sh, sx, arm, neck, nz; b = s.bone; b("body", "root", (0, hip, 0)); b("head", "body", (0, neck, nz))
        for sd, q in (("l", 1), ("r", -1)):
            b(f"arm_{sd}", "body", (sx * q, sh, nz * 0.5)); b(f"arm_{sd}_jt", f"arm_{sd}", (sx * q, sh - arm[0], nz * 0.5), (-10, 0, 0)); b(f"leg_{sd}", "body", (hx * q, hip, 0)); b(f"leg_{sd}_jt", f"leg_{sd}", (hx * q, hip * 0.5, 0), (3, 0, 0))
        b("weapon", "arm_r_jt", s.hand(-1)); b("shield", "arm_l_jt", s.hand(1))
    def hand(s, q): return (s.sx * q, s.sh - s.arm[0] - s.arm[1] + 0.6, s.nz * 0.5)
    def legs(s, up, low, w=3.9, foot="boot", fw=None, toe=1.4, cuff=None, fh=2.2, splay=7, bare=False):
        k = s.hip * 0.5; fw = fw or w * 1.06
        for sd, q in (("l", 1), ("r", -1)):
            x = s.hx * q; s.soft(f"leg_{sd}", (x, s.hip - k * 0.5 + 0.3, 0), (w, k + 1.0, w * 1.06), up); j = f"leg_{sd}_jt"; s.soft(j, (x, k * 0.5 + 0.9, 0.1), (w * 0.86, k - 0.6, w * 0.92), low); r = (0, -splay * q, 0); piv = (x, 0, 0)
            s.box(j, (x, fh / 2, -toe * 0.55), (fw, fh, fw * 1.05 + toe), foot, r, piv); s.box(j, (x, fh * 0.36, -toe - fw * 0.42), (fw * 0.84, fh * 0.72, fw * 0.6), foot, r, piv)
            if bare: [s.box(j, (x + (i - 1) * fw * 0.32, 0.5, -toe - fw * 0.78), (0.7, 0.8, 1.1), "claw", r, piv) for i in range(3)]
            else: s.box(j, (x, 0.3, -toe * 0.55), (fw + 0.4, 0.6, fw * 1.05 + toe + 0.5), "sole", r, piv)
            if cuff: s.box(j, (x, k - 0.9, 0.1), (w * 1.12, 1.3, w * 1.14), cuff); s.box(j, (x, k - 2.0, 0.1), (w * 1.0, 1.2, w * 1.02), cuff)
    def torso(s, kind, chest=(9.0, 5.4), waist=(7.6, 4.6), belt="strap", buckle="brass", top=None):
        h = s.sh + 0.9 - s.hip; cw, cd = chest; ww, wd = waist; y = s.hip; s.soft("body", (0, y + h * 0.24, 0), (ww, h * 0.54, wd), kind); s.soft("body", (0, y + h * 0.70, s.nz * 0.4), (cw, h * 0.56, cd), kind)
        for q in (1, -1): s.box("body", (cw * 0.31 * q, s.sh + 0.55, s.nz * 0.5), (cw * 0.42, 1.6, cd * 0.72), top or kind, (0, 0, -16 * q))                    # the slope of the shoulder
        if belt: s.box("body", (0, y + 0.5, 0), (ww + 0.5, 1.5, wd + 0.5), belt); s.box("body", (0, y + 0.5, -wd / 2 - 0.4), (1.9, 1.9, 0.7), buckle) if buckle else None
    def arms(s, up, low, hand, w=3.0, cuff=None, hw=None, puff=1.0):
        a, f = s.arm; hw = hw or w * 0.92; z = s.nz * 0.5
        for sd, q in (("l", 1), ("r", -1)):
            x = s.sx * q; s.soft(f"arm_{sd}", (x, s.sh - a * 0.5 + 0.7, z), (w * puff, a + 1.5, w * 1.04 * puff), up); j = f"arm_{sd}_jt"; y = s.sh - a; s.soft(j, (x, y - f * 0.40, z), (w * 0.88, f * 0.92, w * 0.94), low); s.box(j, (x, y - f + 0.55, z - 0.1), (hw, 2.1, hw * 1.02), hand); s.box(j, (x - q * hw * 0.42, y - f + 0.75, z - hw * 0.42), (hw * 0.34, 1.3, hw * 0.5), hand)
            if cuff: s.box(j, (x, y - f * 0.62, z), (w * 1.06, f * 0.44, w * 1.10), cuff)
    def skull(s, art, kind="skin", size=(7.0, 7.4, 6.8), nose=(1.3, 2.0, 1.2), jaw=None, brow=None, ny=0.44, ears=True):
        """A head over the neck; returns its middle."""
        w, h, d = size; n = s.neck; z = s.nz; s.box("head", (0, n - 0.3, z + 0.3), (w * 0.52, 2.4, d * 0.54), kind); c = (0, n + 0.6 + h / 2, z); s.box("head", c, size, kind, art=art); s.box("head", (0, c[1] + 0.2, z + 0.3), (w + 0.5, h * 0.62, d * 0.72), kind)
        F = z - d / 2
        if nose: s.box("head", (0, n + 0.6 + h * ny - 0.2, F - nose[2] / 2 + 0.15), nose, kind, (-9, 0, 0)); s.box("head", (0, n + 0.6 + h * ny - nose[1] * 0.42, F - nose[2] * 0.62), (nose[0] * 1.35, nose[1] * 0.44, nose[2] * 0.9), kind)
        if jaw: s.box("head", (0, n + 0.9, F + d * 0.28), (w * 0.74, 1.9, d * 0.62), jaw)
        if brow: [s.box("head", (w * 0.235 * q, n + 0.6 + h * 0.60, F - 0.15), (w * 0.34, 0.9, 0.9), brow, (0, 0, -9 * q)) for q in (1, -1)]
        if ears: [s.box("head", (q * (w / 2 + 0.35), n + 0.6 + h * 0.46, z + 0.4), (0.9, 2.1, 1.5), kind, (0, -14 * q, 0)) for q in (1, -1)]
        return c, F

class Beast(Body):
    """legs: F and H are (x, hip height, z, knee height)."""
    def __init__(s, pal, body, F, H, head, tail):
        super().__init__(pal); s.F, s.H = F, H; b = s.bone; b("body", "root", body); b("head", "body", head); b("tail", "body", tail)
        for n, (x, y, z, k) in (("f", F), ("b", H)):
            for sd, q in (("l", 1), ("r", -1)): b(f"leg_{n}{sd}", "body", (x * q, y, z)); b(f"leg_{n}{sd}_jt", f"leg_{n}{sd}", (x * q, k, z + (0.8 if n == "b" else 0.3)), (4 if n == "f" else -6, 0, 0))
    def leg(s, n, up, low, paw, w, thigh=None, claws=3, pw=None, ph=1.5, hoof=None, out=0.0):
        """A foreleg goes straight down; a hind leg is thick above, goes forward to the knee and back to the hock."""
        x, y, z, k = s.F if n == "f" else s.H; pw = pw or w * 1.15; t = thigh or w * 1.3
        for sd, q in (("l", 1), ("r", -1)):
            X = x * q; u, j = f"leg_{n}{sd}", f"leg_{n}{sd}_jt"
            if n == "f": s.soft(u, (X + out * q, (y + k) / 2 + 0.6, z), (t, y - k + 2.0, t * 1.15), up); s.soft(j, (X, k / 2 + 0.6, z + 0.2), (w * 0.84, k + 0.4, w * 0.9), low)
            else: s.soft(u, (X + out * q, (y + k) / 2 + 0.9, z), (t, y - k + 2.4, t * 1.45), up); s.box(u, (X, k + 0.6, z - 0.1), (w, 2.4, w * 1.15), up, (-14, 0, 0)); s.soft(j, (X, k / 2 + 0.7, z + 0.9), (w * 0.80, k + 0.6, w * 0.84), low, (8, 0, 0), (X, 0, z + 0.9))
            zz = z - w * 0.2 if n == "f" else z + 0.1
            if hoof: s.box(j, (X, 1.0, zz), (w * 0.95, 2.0, w * 1.1), hoof); continue
            s.box(j, (X, ph / 2, zz), (pw, ph, pw * 1.25), paw); [s.box(j, (X + (i - (claws - 1) / 2) * pw / claws, ph * 0.36, zz - pw * 0.70), (pw / claws * 0.72, ph * 0.72, pw * 0.34), paw) for i in range(claws)]; [s.box(j, (X + (i - (claws - 1) / 2) * pw / claws, 0.35, zz - pw * 0.95), (0.5, 0.6, pw * 0.32), "claw") for i in range(claws)]

class Bug(Body):
    """legs: a list of (hip, knee, foot) for the left side."""
    need = ("tail", "claw_l", "claw_r", "leg_l4", "leg_r4")
    def __init__(s, pal, body, head):
        super().__init__(pal); s.bone("body", "root", body); s.bone("head", "body", head)
    def leg(s, i, hip, knee, foot, up, low, w=(1.6, 0.8), joint=None, spur=None):
        for sd, q in (("l", 1), ("r", -1)):
            a, b, c = (A(p[0] * q, p[1], p[2]) for p in (hip, knee, foot)); n = f"leg_{sd}{i}"; s.bone(n, "body", a); s.bone(n + "_jt", n, b); L = np.linalg.norm(b - a); M = np.linalg.norm(c - b); m = b + (c - b) * 0.52
            s.spar(n, tuple(a), aim(*(b - a)), L, w[0], up, w[0] * 1.1); s.spar(n + "_jt", tuple(b), aim(*(m - b)), M * 0.54, (w[0] + w[1]) / 2 * 0.95, low); s.spar(n + "_jt", tuple(m), aim(*(c - m)), M * 0.50, w[1], low)
            if joint: s.box(n + "_jt", b, (w[0] * 1.25,) * 3, joint, aim(*(c - b)))
            if spur: s.lock(n + "_jt", tuple(b + (c - b) * 0.3), (0.7 * q, 0.5, 0), 1.6, 0.7, 0.3, spur, n=1)

# ---------------------------------------------------------------- putting it in
def turned(R, pose=None):
    """The highest point of all its boxes, as it stands."""
    M = R.fk(pose or {}); top = 0
    for n, b in R.bones.items():
        for c in b["cubes"]:
            m = R.cube_mat(M[n], c); o, s = A(*c["o"]), A(*c["s"])
            for i in range(8): top = max(top, (m @ np.append(K.TT.flip(o + s * A(i & 1, i >> 1 & 1, i >> 2 & 1)), 1))[1])
    return top
FIT = set()                                                                                # those set to the old one's height, whatever they are built at
def write(rp, makers, src=None):
    """makers: key -> a function giving a Body. src: where the old ones are read, if not where the new ones go."""
    src = src or rp; out = {}
    for key, fn in makers.items():
        import fieldcute; R = fn(); gp = f"{src}/models/entity/m_{key}.geo.json"; ep = f"{src}/entity/m_{key}.entity.json"; e = json.load(open(ep)); E_ = e["minecraft:client_entity"]["description"]; sc = E_["scripts"]; top0 = turned(R)
        if not os.path.exists(gp): gp = f"{src}/models/entity/{E_['geometry']['default'].split('.')[-1]}.geo.json"                                      # (it wore another's model till now)
        R = fieldcute.touch(key, R).done(); old = json.load(open(gp))["minecraft:geometry"][0]; d = {**old["description"], "identifier": f"geometry.rpg.m_{key}"}; E_["geometry"]["default"] = d["identifier"]
        if key in FIT: sc["scale"] = "%.3f" % (float(str(sc.get("scale", 1))) * max([c["origin"][1] + c["size"][1] for b in old["bones"] for c in b.get("cubes", [])]) * R.fit / top0)      # as tall in the world as it was
        names = {b["name"] for b in old["bones"]}; lost = names - set(R.bones)
        up = "body" if "body" in R.bones else next(iter(R.bones))
        for n in sorted(lost): R.bone(n, up, R.bones[up]["pivot"]) if key in FIT or not any(b["name"] == n and b.get("cubes") for b in old["bones"]) else None
        R.lost = {n for n in lost if n not in R.bones}; png = f"{rp}/textures/entity/mobs/m_{key}.png"; os.makedirs(os.path.dirname(png), exist_ok=True); os.makedirs(f"{rp}/models/entity", exist_ok=True); os.makedirs(f"{rp}/entity", exist_ok=True)
        g = R.build(d["identifier"], png); G = g["minecraft:geometry"][0]; im = Image.open(png); a = np.asarray(im)[..., 3]; h = 32; used = np.nonzero(a.any(1))[0].max() + 1; wd = np.nonzero(a.any(0))[0].max() + 1
        while h < used: h *= 2
        im.crop((0, 0, 512, h)).save(png, optimize=True); G["description"].update({k: v for k, v in d.items() if k.startswith("visible")}, texture_width=512, texture_height=h); json.dump(g, open(f"{rp}/models/entity/m_{key}.geo.json", "w"), separators=(",", ":"))
        top = turned(R); S_ = float(str(sc.get("scale", 1)))
        import re
        sc["initialize"] = [re.sub(r"rpg_hpy = [\d.]+", "rpg_hpy = %.2f" % (top + 4 / S_), x) for x in sc["initialize"]]
        if isinstance(R, Man) and key in FIT: sc["initialize"] = [re.sub(r"(v\.jt_arm_[lr]_x) = [-\d.]+; (v\.jt_arm_[lr]_y) = [-\d.]+; (v\.jt_arm_[lr]_z) = [-\d.]+", r"\1 = -1; \2 = 0; \3 = 0", x) for x in sc["initialize"]]      # the elbow's axis, for an arm that hangs
        json.dump(e, open(f"{rp}/entity/m_{key}.entity.json", "w"), ensure_ascii=False, indent=1)
        out[key] = (R.count, h, round(top, 1), sorted(R.lost))
    return out
def sheet(rp, keys, path, old=None, size=330, cols=6, yaw=30, pitch=10):
    """Pictures of them: with `old`, each one's old look beside it."""
    import geoview as V
    G, E = V.pack(rp); ims = []; GO, EO = V.pack(old) if old else (None, None)
    for k in keys:
        if old: ims.append(V.label(V.of(old, GO, EO["rpg:m_" + k], size=(size, size), yaw=yaw, pitch=pitch), ""))
        ims.append(V.label(V.of(rp, G, E["rpg:m_" + k], size=(size, size), yaw=yaw, pitch=pitch), k))
    V.cells(ims, cols).save(path)
@style
def leafy(w, h, f, base, seed, g):
    """Foliage: leaf over leaf, dark between, the tips lit."""
    y, x = np.mgrid[0:h, 0:w]; r = y // 2; xx = x + (r % 2) * 2; n = np.array([[K._hash(a // 3, b, seed) for a, b in zip(p, q)] for p, q in zip(xx, r)]); v = 0.72 + 0.46 * n + 0.10 * (y % 2 == 0) - 0.14 * (xx % 3 == 2) + 0.06 * BB.blotch(w, h, seed); return cool(val(base, v), v), None
@style
def gauze(w, h, f, base, seed, g):
    """A fly's wing: dark veins, and between them more air than wing."""
    y, x = np.mgrid[0:h, 0:w]; c = val(base, 0.9 + 0.12 * hsh(w, h, seed)); v = (x % 5 == (y // 3) % 2 * 2) | (y % 4 == 0); c[v] = A(*base) * 0.52; a = np.where(v, 255, np.where((x + y) % 2 == 0, 255, 0)).astype(int); a[:, -1] = 255; a[-1] = 255; return c, a
@style
def scute(w, h, f, base, seed, g):
    """Horn in plates: rings inside each, a dark seam between."""
    n = max(1, round(w / 8)); m = max(1, round(h / 8)); y, x = np.mgrid[0:h, 0:w]; u = (x * n / w) % 1; t = (y * m / h) % 1; d = np.maximum(np.abs(u - 0.5), np.abs(t - 0.5)) * 2; v = 1.16 - 0.34 * d + 0.07 * (np.floor(d * 5) % 2) + 0.05 * hsh(w, h, seed); v = np.where(d > 0.90, 0.62, v); return cool(val(base, v), v), None
@style
def flame(w, h, f, base, seed, g):
    """Fire as it is carved on a print: pale at the root, its own colour above, dark and broken at the tip."""
    y = np.linspace(g[1], g[0], h)[:, None]; x = np.linspace(-1, 1, w)[None]; n = hsh(w, h, seed); k = np.clip(y + 0.12 * (n - 0.5) + 0.10 * np.abs(x), 0, 1); b = A(*base); c = np.where((k < 0.30)[..., None], b * 0.45 + A(140, 138, 124), np.where((k < 0.68)[..., None], b, b * 0.62)); a = np.full((h, w), 255); a[(k > 0.90) & (n < 0.5)] = 0; return c, a
@style
def charm(w, h, f, base, seed, g):
    """A strip of paper with a painted figure that is no letter of any tongue: a loop, a fork, dots."""
    c = A(*base) * (0.94 + 0.08 * hsh(w, h, seed))[..., None]
    if f in (1, 3) and w >= 4 and h >= 7:
        r = A(146, 52, 42); m = (w - 1) / 2; o = min(w * 0.40, 2.6); yy, xx = np.mgrid[0:h, 0:w]                                 # two eyes in rings, one over the other, and a row of drops between
        for cy in (1 + o, h - 2 - o) if h > 4.5 * o + 2 else (h / 2 - 0.5,): d = np.abs(xx - m) + np.abs(yy - cy); c[np.abs(d - o) < 0.55] = r; c[int(round(cy)), int(round(m))] = r
        if h > 4.5 * o + 4: c[h // 2, ::2] = r
    return c, None
def hollow(skin, hole=(30, 28, 40), glow=None, mouth=True, eye=0.44, drip=False):
    """A dead face: pits for eyes, a pit for a mouth."""
    def art(f, w, h):
        x = np.linspace(-1, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; v = 1.05 - 0.20 * x ** 2 - 0.26 * y + 0.05 * hsh(w, h, 3); c = cool(val(skin, v), v) * K.FACE_LIT[f]
        if f != 1: return c
        r = int(eye * h); m = (w - 1) / 2
        for s in (-1, 1):
            q = int(round(m + s * w * 0.23)); c[r - 1:r + 3, max(0, q - 1):q + 2] = hole; c[r - 2, max(0, q - 1):q + 2] *= 0.7; c[r + 3:r + 5, q] = A(*hole) * 0.5 + c[r + 3, q] * 0.5
            if drip: c[r + 3:min(h, r + 8), q] = A(*hole) * 0.8 + 10
            if glow is not None: c[r:r + 2, q] = glow
        if mouth: a = int(h * 0.74); c[a:a + 3, int(w * 0.36):int(math.ceil(w * 0.64))] = hole; c[a - 1, int(w * 0.36):int(math.ceil(w * 0.64))] *= 0.74
        return c
    return art
