"""Sword-qi pictures (검기): the shared painting core, and the table of every qi (docs/sword_qi_design.md).

Each qi is ONE picture particle (a flipbook), laid by BP/scripts/qi.js along the way the blade travels - as the White
Tiger's claw mark is (tools/tigermark.py). Every qi has a painter of its own (tools/qi_*.py): its own silhouette, its own
graphic language, its own life (how it is torn in, how it hangs, how it ends). This file is the toolbox they share.

Conventions for an "along" picture (face "along", the default): the picture lies on its side - the blade travels LEFT
TO RIGHT across it: x = 0 where the cut begins, x = W where it ends; y is across the cut (y < H/2 the outer, lit side).
A "face" picture (face "xyz") always faces the eye: rings, blossoms, gears, butterflies.

A painter is `paint(spec) -> list of frames`, each frame an (H*S, W*S, 4) uint8 RGBA array, S = SCALE (2). Work in
canvas units (W x H) through Canvas.xx / Canvas.yy; S only sets how finely it is drawn.

    python3 tools/qiart.py out_dir [name ...]     # gallery: every frame of each qi, and its swipe seen as in play
"""
import importlib, math, os, random, sys
import numpy as np

SCALE = 2
INK = (10, 10, 18)


# ---------------------------------------------------------------- noise
def _h(a, b, seed):
    v = (a * 374761393 + b * 668265263 + seed * 982451653) & 0xFFFFFFFF
    v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF
    return (v & 0xFFFF) / 65535.0


def noise(x, y, seed=0):
    """Smooth value noise in 0..1."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); xf, yf = x - xi, y - yi
    sx, sy = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (_h(xi, yi, seed) * (1 - sx) + _h(xi + 1, yi, seed) * sx) * (1 - sy) + (_h(xi, yi + 1, seed) * (1 - sx) + _h(xi + 1, yi + 1, seed) * sx) * sy


def fbm(x, y, seed=0, octaves=4):
    v, a, f, t = 0.0, 0.5, 1.0, 0.0
    for o in range(octaves):
        v = v + a * noise(x * f, y * f, seed + o * 17); t += a; a *= 0.5; f *= 2.0
    return v / t


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return np.clip(x, a, b)
def smooth(e0, e1, x): t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def ease_out(t): t = np.clip(t, 0, 1); return 1 - (1 - t) ** 3
def ease_in(t): t = np.clip(t, 0, 1); return t ** 3


def mix(c0, c1, t):
    """Colour blend; t may be an array (gives an (..., 3) array)."""
    t = np.asarray(t, float)[..., None] if np.ndim(t) else t
    return np.asarray(c0, float) * (1 - t) + np.asarray(c1, float) * t


def hexc(s): s = s.lstrip("#"); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- the canvas
class Canvas:
    """RGBA in floats (colour 0..255, alpha 0..1), straight alpha. Paint back to front with over()."""

    def __init__(self, W, H, S=None):
        self.S = S or SCALE; self.W, self.H = W, H
        h, w = int(H * self.S), int(W * self.S)
        self.rgb = np.zeros((h, w, 3)); self.a = np.zeros((h, w))
        self.yy, self.xx = (np.mgrid[0:h, 0:w].astype(float) + 0.5) / self.S

    def over(self, alpha, col):
        """Paint `col` (a colour, or an (h, w, 3) array) with coverage `alpha` (a mask or an array 0..1) over what is there."""
        al = np.clip(np.asarray(alpha, float), 0, 1)
        if al.ndim == 0: al = np.full(self.a.shape, float(al))
        col = np.broadcast_to(np.asarray(col, float), self.rgb.shape)
        na = al + self.a * (1 - al)
        w = np.where(na > 1e-6, al / np.maximum(na, 1e-6), 0)[..., None]
        self.rgb = self.rgb * (1 - w) + col * w; self.a = na

    def under(self, alpha, col):
        """Paint behind what is there (a glow, a halo)."""
        al = np.clip(np.asarray(alpha, float), 0, 1)
        col = np.broadcast_to(np.asarray(col, float), self.rgb.shape)
        na = self.a + al * (1 - self.a)
        w = np.where(na > 1e-6, self.a / np.maximum(na, 1e-6), 0)[..., None]
        self.rgb = col * (1 - w) + self.rgb * w; self.a = na

    def outline(self, col=INK, width=1.0, thresh=0.5, alpha=1.0):
        """A hard ink line round everything painted so far (`width` in canvas units)."""
        m = self.a > thresh; ring = dilate(m, max(1, int(round(width * self.S)))) & ~m
        self.under(ring * alpha, col)

    def glow(self, col, radius, strength=0.6, src=None):
        """A soft halo behind (from `src`, a coverage array; default what is painted)."""
        src = self.a if src is None else src
        b = blur(src, radius * self.S)
        self.under(np.clip(b * strength * 1.6, 0, 1) * (1 - (self.a > 0.98)), col)

    def erase(self, alpha):
        self.a = self.a * (1 - np.clip(alpha, 0, 1))

    def fade(self, k):
        self.a = self.a * k

    def frame(self):
        out = np.zeros(self.rgb.shape[:2] + (4,), np.uint8)
        out[..., :3] = np.clip(self.rgb, 0, 255).astype(np.uint8)
        out[..., 3] = np.clip(self.a * 255, 0, 255).astype(np.uint8)
        return out


def dilate(m, r):
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:] |= out[:-1]; n[:-1] |= out[1:]; n[:, 1:] |= out[:, :-1]; n[:, :-1] |= out[:, 1:]
        out = n
    return out


def blur(a, r):
    """Box blur, three passes (close to a gaussian of radius r pixels)."""
    r = max(1, int(round(r)))
    out = np.asarray(a, float)
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(out, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="constant")
            c = np.cumsum(p, axis=ax)
            if ax == 0: out = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
            else: out = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return out


# ---------------------------------------------------------------- shapes
def polyline(cv, pts):
    """For a polyline (list of (x, y) in canvas units): each pixel's distance to it, where along it (u 0..1) its nearest
    point is, and which side it is on (+1 / -1, + is to the right of travel, i.e. y+ for a left-to-right line)."""
    P = np.asarray(pts, float); seg = P[1:] - P[:-1]; ln = np.hypot(seg[:, 0], seg[:, 1]); cum = np.concatenate([[0], np.cumsum(ln)])
    tot = cum[-1] or 1
    best = np.full(cv.xx.shape, 1e9); uu = np.zeros(cv.xx.shape); side = np.ones(cv.xx.shape)
    for i in range(len(seg)):
        if ln[i] < 1e-9: continue
        dx, dy = seg[i] / ln[i]
        rx, ry = cv.xx - P[i, 0], cv.yy - P[i, 1]
        t = np.clip(rx * dx + ry * dy, 0, ln[i])
        px, py = rx - t * dx, ry - t * dy; d = np.hypot(px, py)
        sd = np.sign(-px * dy + py * dx + 1e-12)
        k = d < best; best = np.where(k, d, best); uu = np.where(k, (cum[i] + t) / tot, uu); side = np.where(k, sd, side)
    return best, uu, side


def curve(fn, n=48):
    """Sample a parametric curve fn(u) -> (x, y), u 0..1."""
    return [fn(u) for u in np.linspace(0, 1, n)]


def arc_pts(cx, cy, r, a0, a1, n=48):
    """Points on a circle (degrees, y down)."""
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def stroke(cv, pts, width, u_lo=0.0, u_hi=1.0, soft=0.6):
    """A stroke along `pts` whose half-width is width(u) (a function of u 0..1, or a number), drawn only where
    u_lo <= u <= u_hi. Returns (coverage 0..1, u, across -1..1) - across is the signed position across the stroke."""
    d, u, side = polyline(cv, pts)
    hw = width(u) if callable(width) else np.full(u.shape, float(width))
    hw = np.maximum(hw, 0)
    cov = np.clip((hw - d) * cv.S / soft + 0.5, 0, 1) * (u >= u_lo) * (u <= u_hi) * (hw > 0.05)
    across = np.clip(d / np.maximum(hw, 1e-6), 0, 1) * side
    return cov, u, across


def taper(u, start=0.15, end=0.85, p0=0.7, p1=1.3):
    """0 at both ends, 1 in the middle: a blade's width along its length (sharp ends)."""
    a = np.clip(u / max(start, 1e-6), 0, 1) ** p0
    b = np.clip((1 - u) / max(1 - end, 1e-6), 0, 1) ** p1
    return np.minimum(a, b)


def crescent_w(u, peak=0.4, p=0.85):
    """The slender-crescent width: sharp at both ends, widest a little before the middle."""
    q = np.clip(u, 0, 1) ** (math.log(0.5) / math.log(peak))
    return np.sin(np.pi * q) ** p


def bands(t, cols, edges):
    """Hard colour bands: cols[i] where edges[i-1] <= t < edges[i]. Returns an (..., 3) array."""
    out = np.zeros(np.shape(t) + (3,)); t = np.asarray(t)
    idx = np.searchsorted(np.asarray(edges), t)
    for i, c in enumerate(cols): out[idx == i] = c
    return out


def polygon(cv, pts):
    """Coverage of a filled polygon (canvas units), anti-aliased lightly."""
    from PIL import Image, ImageDraw
    im = Image.new("L", (cv.rgb.shape[1] * 2, cv.rgb.shape[0] * 2), 0)
    ImageDraw.Draw(im).polygon([(x * cv.S * 2, y * cv.S * 2) for x, y in pts], fill=255)
    a = np.asarray(im.resize((cv.rgb.shape[1], cv.rgb.shape[0]), Image.BILINEAR), float) / 255
    return a


def disc(cv, x, y, r):
    return np.clip((r - np.hypot(cv.xx - x, cv.yy - y)) * cv.S + 0.5, 0, 1)


# ---------------------------------------------------------------- the table
# name: (module, painter, frame W, H, frames, variants, face, life s, length in blocks at size 1, material, behaviour)
# behaviour (qi.js): {"b": "stay"|"fly"|"boomerang"|"delay"|"fall"|"ground"|"scatter"|"echo"|"ring", ...params}
QI = {}
TESTS = {}      # name: (English, Korean, sword kind, blade tint (r, g, b), icon colours (light, base, dark), tier "S"|"A")


def register(name, painter, W, H, N=12, V=1, face="along", life=0.8, length=3.0, material="blend", beh=None,
             en="", ko="", kind="sword", tint=(1, 1, 1), icon=("#ffffff", "#cccccc", "#666666"), tier="A", module=None):
    QI[name] = dict(name=name, painter=painter, W=W, H=H, N=N, V=V, face=face, life=life, length=length, material=material,
                    beh=beh or {"b": "stay"}, module=module)
    TESTS[name] = dict(en=en, ko=ko, kind=kind, tint=tint, icon=icon, tier=tier)


MODULES = ["qi_s1", "qi_s2", "qi_r1", "qi_r2", "qi_b1"]


def load():
    """Import every painter module (each registers its qi)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    for m in MODULES:
        try: importlib.import_module(m)
        except ModuleNotFoundError as e:
            if e.name != m: raise
    return QI


def render(name):
    """All frames of every variant: (V, N) list of uint8 frames."""
    q = QI[name]; out = []
    for v in range(q["V"]):
        random.seed(hash((name, v)) & 0xFFFF)
        fr = q["painter"](dict(q, v=v))
        assert len(fr) == q["N"], f"{name}: {len(fr)} frames, expected {q['N']}"
        exp = (int(q["H"] * SCALE), int(q["W"] * SCALE), 4)
        for f in fr: assert f.shape == exp, f"{name}: frame {f.shape}, expected {exp}"
        out.append(fr)
    return out


def sheet(frames):
    return np.concatenate(frames, axis=1)


def write(folder):
    """The textures: bw_qi_<name><v>.png (frames side by side)."""
    from PIL import Image
    load()
    for name in QI:
        for v, fr in enumerate(render(name)):
            Image.fromarray(sheet(fr), "RGBA").save(os.path.join(folder, f"bw_qi_{name}{v}.png"))


# ---------------------------------------------------------------- the gallery (what the judge looks at)
def gallery(out_dir, names=None):
    """For each qi: <name>_frames.png (every frame on dark and light grounds) and <name>_play.png (five moments of a
    swipe as seen in play: the picture laid along a down-right cut, a level cut and a rising cut, over sky and grass)."""
    from PIL import Image
    load(); os.makedirs(out_dir, exist_ok=True)
    for name in (names or QI):
        q = QI[name]; fr = render(name)
        rows = []
        for vfr in fr:
            for bg in ((28, 30, 40), (150, 170, 190)):
                strip = Image.new("RGBA", (sum(f.shape[1] for f in vfr) + 4 * len(vfr), vfr[0].shape[0] + 8), bg + (255,))
                x = 2
                for f in vfr: strip.alpha_composite(Image.fromarray(f, "RGBA"), (x, 4)); x += f.shape[1] + 4
                rows.append(strip)
        W_ = max(r.width for r in rows); im = Image.new("RGBA", (W_, sum(r.height for r in rows)), (0, 0, 0, 255)); y = 0
        for r in rows: im.paste(r, (0, y)); y += r.height
        im.save(os.path.join(out_dir, f"{name}_frames.png"))
        play(q, fr, os.path.join(out_dir, f"{name}_play.png"))


def play(q, fr, path):
    """Five moments of the qi in play, for three cuts (rows): its picture at its true size against a scene 6 blocks
    wide, the camera about 3 blocks behind - as a player would see it."""
    from PIL import Image
    Wd, Hd = 420, 260; PX = Wd / 6.0                       # pixels per block at the cut's distance
    ts = [0.06, 0.2, 0.4, 0.62, 0.85]
    cuts = [(-35, 0), (180, 1), (30, 2)]
    out = Image.new("RGBA", (Wd * len(ts), Hd * len(cuts)), (0, 0, 0, 255))
    for r, (ang, k) in enumerate(cuts):
        for c, t in enumerate(ts):
            bg = np.zeros((Hd, Wd, 4), np.uint8); bg[..., 3] = 255
            gy = np.linspace(0, 1, Hd)[:, None]
            bg[..., 0] = (96 + 40 * gy).astype(np.uint8); bg[..., 1] = (126 + 40 * gy).astype(np.uint8); bg[..., 2] = (168 + 30 * gy).astype(np.uint8)
            bg[int(Hd * 0.66):, :, :3] = (70, 100, 58)
            scene = Image.fromarray(bg, "RGBA")
            f = fr[min(len(fr) - 1, k % len(fr))][min(q["N"] - 1, int(t * q["N"]))]
            im = Image.fromarray(f, "RGBA")
            L = q["length"] * PX
            hgt = L * q["H"] / q["W"]
            im = im.resize((max(2, int(L)), max(2, int(hgt))), Image.NEAREST)
            if q["face"] == "along": im = im.rotate(ang, expand=True, resample=Image.NEAREST)
            scene.alpha_composite(im, (int(Wd / 2 - im.width / 2), int(Hd * 0.45 - im.height / 2)))
            out.paste(scene, (c * Wd, r * Hd))
    out.save(path)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import qiart                                   # (the painters register into the module, not into __main__)
    out = sys.argv[1] if len(sys.argv) > 1 else "qi_gallery"
    qiart.gallery(out, sys.argv[2:] or None)
    print(len(qiart.QI), "qi:", " ".join(qiart.QI))
