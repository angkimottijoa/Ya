"""Sword qi bent round the blade's real path.

A qi's painter (tools/qi_*.py) draws it on a straight strip. Laid flat in front of the player that strip is a picture in the
air; here it is bent into the shapes a sword really cuts, in the frame every elemental stroke of the pack uses
(elemfx.py: a square whose centre is the pivot of the swing, the cut opening round +x from the bottom to the top):

  arc    a crescent of 235 degrees wrapped round the swordsman - level, rising and falling cuts
  ring   a spiral of 400 degrees whose tail starts close in and whose head comes out past it - spinning cuts
  lance  a spearhead drawn out along its flight (this one lies along +x of a long picture) - thrusts

Each opens behind a sweeping edge, tail to head, and then lives and ends as its painter drew it.

    python3 tools/qiwarp.py out.png [name ...]     # contact sheet
"""
import math, os, sys
import numpy as np
import qiart

NF = 10                        # frames of each
N = 208                        # arc and ring: frame side (px)
LW, LH = 224, 80               # lance: frame size
SPAN, TURN = 235.0, 400.0
OPEN = [0.42, 0.8, 1.05]       # how far the edge has swept in the first frames (ring and lance: a frame later)
OPEN_RING = [0.3, 0.58, 0.84, 1.08]


def spine(fr):
    """The strip's middle line, as a fraction of its height for each of its columns (a parabola fitted to what is painted)."""
    a = np.max([f[..., 3].astype(float) for f in fr[2:8]], axis=0); H, W = a.shape
    m = a.sum(0); y = (a * np.arange(H)[:, None]).sum(0) / np.maximum(m, 1e-6) / H
    x = np.linspace(-1, 1, W); keep = m > m.max() * 0.08
    if keep.sum() < 8: return np.full(W, 0.5)
    p = np.polyfit(x[keep], y[keep], 2, w=np.sqrt(m[keep]))
    return np.clip(np.polyval(p, x), 0.15, 0.85)


def sample(f, u, v):
    """Premultiplied bilinear sample of the strip at u, v in 0..1 (nothing outside it)."""
    H, W = f.shape[:2]; x, y = u * W - 0.5, v * H - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    def at(yy, xx):
        ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
        return f[np.clip(yy, 0, H - 1), np.clip(xx, 0, W - 1)] * ok[..., None]
    return (at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy) + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy


def premul(f):
    g = f.astype(float) / 255; g[..., :3] *= g[..., 3:]; return g


def finish(p):
    a = np.clip(p[..., 3:], 0, 1); rgb = np.where(a > 1e-4, p[..., :3] / np.maximum(a, 1e-4), 0)
    return np.ascontiguousarray((np.clip(np.concatenate([rgb, a], -1), 0, 1) * 255 + 0.5).astype(np.uint8))


def edge(u, hi, soft=0.05):
    return np.clip((hi - u) / soft, 0, 1)


def picks(fr, opening):
    """Which of the painter's frames each of ours shows: while it opens, what it is when whole; then its own life."""
    cover = np.array([(f[..., 3] > 40).sum() for f in fr], float); full = int(np.argmax(cover[1:9] >= cover.max() * 0.8)) + 1
    k = len(opening); lead = [min(full, 2 + i) if i < k - 1 else full for i in range(k)]
    rest = np.linspace(full, len(fr) - 1, NF - k + 1)[1:]
    return lead + [int(round(x)) for x in rest], full


# What kind of weapon it comes off decides the shape of the cut (and how it moves: BP/scripts/qi.js FORMS), whatever is painted in it:
#   span: how far round it goes; thick: how broad; draw: its tail starts close in, a long drawn cut
#   cuts: no crescent but straighter strokes, each (from, to, how far it is bowed outward, how broad, how much broader at its end, how many frames after the first)
KIND = {"rex_tide": "spear", "rex_ice": "spear", "rex_star": "staff", "rex_judge": "mace", "rex_night": "saber", "rex_levi": "dagger", "rex_drake": "greatsword"}
FORM = {"sword": {}, "staff": {}, "greatsword": {"span": 228, "thick": 1.28}, "saber": {"span": 300, "thick": 0.9, "draw": 0.46}, "spear": {"span": 190, "thick": 0.66},
        "longsword": {"cuts": [((-0.30, -0.97), (-0.12, 0.97), 0.62, 0.56, 0.0, 0)]},                                                    # one long clean stroke, hardly bent
        "dagger": {"cuts": [((-0.30, -0.80), (0.86, 0.52), 0.13, 0.42, 0.0, 0), ((0.80, -0.62), (-0.36, 0.74), -0.12, 0.42, 0.0, 1), ((-0.52, 0.02), (0.97, -0.10), 0.10, 0.36, 0.0, 2)]},      # three quick ones, over each other
        "axe": {"cuts": [((0.02, -0.92), (0.10, 0.80), 0.40, 0.88, 0.9, 0)]},                                                            # a chop: narrow where it starts, the whole breadth of the blade where it lands
        "mace": {"cuts": [((0.18, -0.72), (0.22, 0.66), 0.20, 1.10, 1.0, 0)]}}                                                           # a blow: short, blunt, broad
def kind(name): return KIND.get(name) or qiart.TESTS[name]["kind"]


def bend(q, fr):
    """{'arc': frames, 'ring': frames, 'lance': frames} of one variant's painted frames."""
    if q["name"].startswith("rex_"): import qi_rexform; return qi_rexform.shapes(q["name"])          # (drawn as they are, not bent)
    if q["name"] == "blackdragon": import qi_blackform; return qi_blackform.shapes()
    F = FORM[kind(q["name"])]; H = q["H"]; sp = spine(fr); W = len(sp); P = [premul(f) for f in fr]
    yy, xx = np.mgrid[0:N, 0:N].astype(float); c = N / 2; x, y = (xx + 0.5 - c) / c, (c - yy - 0.5) / c
    r, th = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    cen = lambda u: np.interp(u, np.linspace(0, 1, W), sp)
    whole = np.max([p[..., 3] for p in P[1:9]], axis=0); ys = np.nonzero(whole.max(1) > 0.1)[0]
    out = {}
    # arc
    t = min(q.get("thick", 0.74), 0.0118 * H); span = F.get("span", SPAN); ks, _ = picks(fr, OPEN)
    def crescent(i):
        u = (th + span / 2) / span; uc = np.clip(u, 0, 1); T = t * F.get("thick", 1); return sample(P[ks[i]], u, cen(uc) - (r - (0.985 - T * 0.5 - F.get("draw", 0) * (1 - uc) ** 2)) / T) * (edge(u, OPEN[i]) if i < len(OPEN) else 1.0 * np.ones_like(u))[..., None]
    def stroke(i, a, b, bow, T, wedge, late):
        if i < late: return np.zeros((N, N, 4))
        L = math.hypot(b[0] - a[0], b[1] - a[1]); d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); u = ((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L; uc = np.clip(u, 0, 1); w = (x - a[0]) * d[1] - (y - a[1]) * d[0] - bow * 4 * uc * (1 - uc); q = i - late if i - late < len(OPEN) else i
        sg = -1 if bow < 0 else 1; return sample(P[ks[q]], u, cen(uc) - sg * w / (T * (0.0118 * H / 0.74) ** 0.5 * (1 - wedge * 0.5 + wedge * uc))) * (edge(u, OPEN[q]) if q < len(OPEN) else 1.0 * np.ones_like(u))[..., None]
    out["arc"] = []
    for i in range(NF):
        if "cuts" not in F: out["arc"].append(finish(crescent(i))); continue
        acc = np.zeros((N, N, 4))
        for c_ in F["cuts"]: g = stroke(i, *c_); acc = g + acc * (1 - g[..., 3:])
        out["arc"].append(finish(acc))
    # ring: two windings, the outer over the inner
    ks, _ = picks(fr, OPEN_RING); tr = min(0.62, 0.0095 * H * F.get("thick", 1)); fs = []
    for i, k in enumerate(ks):
        acc = np.zeros((N, N, 4))
        for w in (0, 1, 2):
            a = (th + 180) + 360 * w - 20; ur = a / TURN; rm = np.minimum(0.48 + 0.36 * np.clip(ur, 0, 1), 0.985 - tr / 2)
            s = sample(P[k], ur, cen(np.clip(ur, 0, 1)) - (r - rm) / tr)
            if i < len(OPEN_RING): s = s * edge(ur, OPEN_RING[i], 0.04)[..., None]
            acc = s + acc * (1 - s[..., 3:])
        fs.append(finish(acc))
    if len(F.get("cuts", ())) > 1:                                   # (short ones: a pinwheel of them, each struck after the last)
        fs = []
        for i in range(NF):
            acc = np.zeros((N, N, 4))
            for q in range(6):
                a, e = math.radians(-150 + 60 * q), math.radians(-150 + 60 * q + 44); g = stroke(i, (math.cos(a) * 0.24, math.sin(a) * 0.24), (math.cos(e) * 0.97, math.sin(e) * 0.97), 0.14, 0.36, 0.0, q // 2); acc = g + acc * (1 - g[..., 3:])
            fs.append(finish(acc))
    out["ring"] = fs
    # lance: the strip's outer half on either side of the line it flies along, drawn to a point
    yy, xx = np.mgrid[0:LH, 0:LW].astype(float); u = (xx + 0.5) / LW; d = (yy + 0.5 - LH / 2) / (LH / 2)
    wide = np.where(u < 0.62, 0.25 + 0.75 * np.sin(u / 0.62 * math.pi / 2) ** 1.3, np.clip((1 - u) / 0.38, 0, 1) ** 0.8) + 1e-3
    ks, _ = picks(fr, OPEN); fs = []
    for i, k in enumerate(ks):
        s = sample(P[k], u * 0.96 + 0.02, cen(u) + 0.1 - np.abs(d) / wide * 0.6) * (np.abs(d) < wide)[..., None]
        if i < len(OPEN): s = s * edge(u, OPEN[i], 0.08)[..., None]
        fs.append(finish(s))
    out["lance"] = fs
    return out


SHAPES = {"arc": (N, N), "ring": (N, N), "lance": (LW, LH)}
def shapes(name):
    if name.startswith("rex_"): import qi_rexform; return {k: qi_rexform.SIZES[k] for k in SHAPES}
    if name == "blackdragon": import qi_blackform; return qi_blackform.SIZES
    return SHAPES


def bent(name):
    """Which qi are bent (the ones that lie along a cut), and how many variants: a late burst needs its own, the others one."""
    q = qiart.QI[name]
    return 0 if q["face"] != "along" else (q["V"] if q["beh"]["b"] == "delay" else 1)


def strip(name):
    """Whether the straight strip is still wanted in the game: for what is not a cut (falling blades) and for waves running along the ground."""
    q = qiart.QI[name]; return q["face"] != "along" or name == "rex_star" or "ground" in (q["beh"]["b"], q["beh"].get("fin", {}).get("b")) or q["beh"].get("fin", {}).get("b") == "fall"


def _job(a):
    name, folder = a
    from PIL import Image
    fr = qiart.render(name); save = lambda f, n: Image.fromarray(qiart.sheet(f), "RGBA").save(os.path.join(folder, n))
    if strip(name):
        for v, f in enumerate(fr): save(f, f"bw_qi_{name}{v}.png")
    for v in range(bent(name)):
        for sh, f in bend(qiart.QI[name], fr[v]).items(): save(f, f"bw_qa_{name}{v}_{sh}.png")
    for pc in qiart.PIECES.get(name, []):
        for v, f in enumerate(qiart.render_piece(pc)): save(f, f"bw_qp_{name}_{pc['name']}{v}.png")


def write(folder):
    from multiprocessing import Pool
    qiart.load()
    with Pool() as p: p.map(_job, [(n, folder) for n in qiart.QI], chunksize=1)


def _prev(name):
    from PIL import Image
    fr = qiart.render(name); return name, {k: [np.asarray(Image.fromarray(x).resize(SHAPES[k])) for x in f] for k, f in bend(qiart.QI[name], fr[0]).items()}


if __name__ == "__main__":
    from multiprocessing import Pool
    from PIL import Image
    qiart.load(); names = sys.argv[2:] or [n for n in qiart.QI if bent(n)]
    with Pool() as p: res = p.map(_prev, names, chunksize=1)
    rows = []
    for n, b in res:
        im = Image.new("RGBA", (N * 9 + LW * 3, N), (66, 76, 90, 255))
        for i, k in enumerate((0, 1, 2, 5, 8)): im.alpha_composite(Image.fromarray(b["arc"][k], "RGBA"), (N * i, 0))
        for i, k in enumerate((1, 2, 4, 7)): im.alpha_composite(Image.fromarray(b["ring"][k], "RGBA"), (N * (5 + i), 0))
        for i, k in enumerate((1, 3, 7)): im.alpha_composite(Image.fromarray(b["lance"][k], "RGBA"), (N * 9 + LW * i, 60))
        rows.append(im)
    out = Image.new("RGBA", (rows[0].width, N * len(rows)))
    for i, r in enumerate(rows): out.paste(r, (0, i * N))
    out.save(sys.argv[1]); print(names)
