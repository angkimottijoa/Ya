"""What the heavy three break the ground with (docs/arcania/boss_redesign.md, 강타). All of it is ground, coal and timber: it comes up, stands, and goes back down; nothing shrinks away.

  crack   the line a blow opens: slabs heaved up on either hand of it          burst   the same all round a landing
  ring    the ground jumping outward from a drum beat, low enough to leap      sweep   what a swing tears loose and throws (r, l: the hand it began on)
  chunk   thrown: flies bw:pitch blocks in 0.6 s                               hill    the hill, thrown: 0.9 s
  breath  the furnace emptied forward, turning from its left to its right      prop    the mine coming down on one spot: pebbles first, timber at 0.8 s

and for the coffin and the mountain king (tools/colossi.py):
  spire   grit, then crystal shot up as high as two men at 0.5 s; it stands until something breaks it     shatter  that breaking
  draw    what the open coffin breathes in                                      aval    a slope let go: fifteen blocks in 0.9 s, six wide
  rock    what he threw, left lying: something to stand behind

    python3 tools/heavy_fx.py out_dir [names]"""
import json, math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, heavies as HV
from bosskit import A, Rig, Clip
from bigbody import blob, round_
PAL = HV.PAL
MAT = {"earth": dict(slab=("soil", "rock", "rockD"), top="turf", bit=("soil", "rock", "root")), "coal": dict(slab=("coal", "coalD", "coal"), top="ember", bit=("coal", "ember", "glow")), "clay": dict(slab=("leather", "leatherD", "rockD"), top="leather", bit=("leather", "rockD", "leatherD")),
       "crystal": dict(slab=("cry", "cryD", "tombD"), top="cryL", bit=("cry", "cryL", "cryD")), "frost": dict(slab=("peak", "peakD", "ice"), top="snow", bit=("snow", "peak", "ice"))}
def start(name, L, seed=4, tex=512): R = Rig(name, tex, PAL, 1); R.bone("facing", None, (0, 0, 0)); return R, Clip(L), np.random.default_rng(seed)
def slab(R, c, r, k, x, z, yaw, w, h, d, t, tilt, m, L, stay=1.35, gone=None):
    """One piece of the ground: thrust up, leaning (tilt) away along its own +z... and let down again."""
    y_ = R.bone(f"y{k}", "facing", (x, 0, z), (0, yaw, 0)); b = R.bone(f"s{k}", y_, (x, 0, z)); kind = m["slab"][int(r.integers(3))]; R.cube(b, (x - w / 2, -4, z - d / 2), (w, h + 4, d), kind); R.cube(b, (x - w * 0.36, h - 1, z - d * 0.42), (w * 0.72, h * 0.28, d * 0.84), kind); R.cube(b, (x - w / 2 - 0.3, h - 2.2, z - d / 2 - 0.3), (w + 0.6, 2.4, d + 0.6), m["top"])
    R.cube(b, (x + w * 0.30, -4, z - d * 0.4), (w * 0.4, h * 0.66 + 4, d * 0.8), m["slab"][int(r.integers(3))], rot=(0, 0, -9), pivot=(x + w * 0.3, 0, z)); u = r.uniform(-7, 7); H = h * 1.45 + 5; tilt = -tilt
    c.key(f"s{k}.p", (0, (0, -H, 0)), (t, (0, -H, 0)), (t + 0.10, (0, 1.6, 0), "o"), (t + 0.20, (0, 0, 0)), (stay, (0, 0, 0)), (stay + gone if gone else L, (0, -H, 0), "i")); c.key(f"s{k}", (0, (0, 0, 0)), (t, (0, 0, 0)), (t + 0.16, (tilt * 1.15, 0, u), "o"), (t + 0.28, (tilt, 0, u)), (stay, (tilt, 0, u)), (L, (tilt * 1.3, 0, u * 1.5)))
def clod(R, c, r, k, p, v, t, w, m, L, g=250.0):
    """Thrown up at t with v, down by weight, and into the ground."""
    b = R.bone(f"c{k}", "facing", p); s = w * r.uniform(0.7, 1.2, 3); R.cube(b, tuple(A(*p) - s / 2), tuple(s), m["bit"][int(r.integers(3))], rot=tuple(r.uniform(0, 90, 3)), pivot=p); T = 2 * v[1] / g; ks = [(0, (0, -30, 0), "l"), (max(0.001, t - 0.001), (0, -30, 0), "l"), (t + 0.001, (0, 0, 0), "l")]; n = 6
    for i in range(1, n + 1): q = T * i / n; ks.append((t + q, (v[0] * q, v[1] * q - g * q * q / 2, v[2] * q), "l"))
    e = ks[-1][1]; ks += [(max(L * 0.8, t + T + 0.05), e, "l"), (L, (e[0], e[1] - w * 2, e[2]), "i")] if t + T < L - 0.1 else []; c.key(f"c{k}.p", *ks); w_ = r.uniform(-500, 500, 3) * T; c.key(f"c{k}", (0, (0, 0, 0)), (t, (0, 0, 0)), (t + T, tuple(w_), "l"), (L, tuple(w_)))
def tongue(seed):
    """A lick of fire, along its length: white at the heart, red where it tears, nothing beyond."""
    def art(f, w, h):
        if f < 4: return np.zeros((h, w, 4))
        rn = np.random.default_rng(seed + f); y, x = np.mgrid[0:h, 0:w]; v = (y + 0.5) / h; v = v if f == 4 else 1 - v; u = np.abs((x + 0.5) / w * 2 - 1); edge = (0.30 + 0.70 * np.sin(np.clip(v * 1.15, 0, 1) * math.pi) ** 0.8) * (0.72 + 0.28 * np.sin(v * 17 + seed) * np.sin(x * 1.3 + seed)); heat = 1 - u / np.maximum(edge, 1e-3); heat = heat * (1.15 - 0.75 * v) - 0.22 * rn.random((h, w)) * v * 1.6
        c = np.dstack([np.interp(heat, (0, 0.12, 0.35, 0.62, 1), q) for q in ((112, 196, 238, 255, 255), (26, 58, 122, 196, 240), (30, 30, 42, 96, 190))]); return np.dstack([c, np.where(heat > 0, 255, 0)])
    return art
def crack(m):
    """Along -z, from just ahead of the one who struck, six blocks on."""
    m = MAT[m]; R, c, r = start("crack", 2.1, 4, 256); n = 0
    for i in range(7):
        z = -(40 + 14.5 * i); g = 1 - 0.07 * i
        for s in (-1, 1): w, h = r.uniform(12, 17) * g, r.uniform(13, 21) * g; slab(R, c, r, n, s * (8 + r.uniform(0, 4)), z + r.uniform(-4, 4), -90 * s + r.uniform(-22, 22), w, h, 5.5 * g, 0.022 * i, r.uniform(26, 48), m, 2.1, 1.25 + 0.03 * i); n += 1
    for i in range(12): z = -r.uniform(40, 125); clod(R, c, r, i, (r.uniform(-7, 7), 1, z), (r.uniform(-55, 55), r.uniform(70, 135), r.uniform(-50, 10)), 0.01 + 0.0016 * abs(z + 40), r.uniform(3, 6), m, 2.1)
    return R, c
def burst(m):
    """All round. Size 1: three and a half blocks."""
    m = MAT[m]; R, c, r = start("burst", 2.1, 7, 256); n = 0
    for rad, k, t in ((25, 7, 0.0), (45, 11, 0.05)):
        for i in range(k): a = 2 * math.pi * (i + 0.5 * (rad > 30)) / k + r.uniform(-0.1, 0.1); w, h = r.uniform(13, 18), r.uniform(9, 15) * (1 if rad < 30 else 0.85); slab(R, c, r, n, rad * math.sin(a), -rad * math.cos(a), -math.degrees(a) + 180, w, h, 6, t + r.uniform(0, 0.03), r.uniform(34, 54), m, 2.1, 1.25 + r.uniform(0, 0.15)); n += 1
    for i in range(14): a = r.uniform(0, 6.28); v = r.uniform(30, 90); clod(R, c, r, i, (20 * math.sin(a), 1, 20 * math.cos(a)), (v * math.sin(a), r.uniform(90, 160), v * math.cos(a)), 0.02, r.uniform(3.5, 6.5), m, 2.1)
    return R, c
def ring(m):
    """Nine blocks in 0.45 s, knee high."""
    m = MAT[m]; R, c, r = start("ring", 1.7, 3); n = 0
    for rad, k, t in ((32, 9, 0.04), (66, 14, 0.14), (101, 19, 0.26), (136, 24, 0.38)):
        for i in range(k): a = 2 * math.pi * (i + r.uniform(-0.2, 0.2)) / k; slab(R, c, r, n, rad * math.sin(a), -rad * math.cos(a), -math.degrees(a) + 180, r.uniform(13, 18), r.uniform(7, 11), 6.5, t, r.uniform(20, 36), m, 1.7, t + 0.24, 0.35); n += 1
    return R, c
def sweep(m, side):
    """Half a circle, low, thrown on ahead of what swung."""
    m = MAT[m]; q = 1 if side == "r" else -1; R, c, r = start("sweep", 1.4, 11, 256)
    for i in range(26): u = r.uniform(0, 1); a = q * math.radians(78 - 150 * u); rad = r.uniform(38, 74); t = 0.05 + 0.16 * u; o = -q * r.uniform(60, 130); v = (o * math.cos(a) + 26 * math.sin(a), r.uniform(45, 105), o * math.sin(a) * 1 - 26 * math.cos(a)); clod(R, c, r, i, (rad * math.sin(a), 2, -rad * math.cos(a)), v, t, r.uniform(3, 7.5), m, 1.4)
    for i in range(7): a = q * math.radians(66 - 21 * i); slab(R, c, r, i, 56 * math.sin(a), -56 * math.cos(a), -math.degrees(a) + 180, r.uniform(9, 14), r.uniform(5, 9), 5, 0.06 + 0.024 * i, 34, m, 1.4, 0.75)
    return R, c
FLY = {"hv_chunk_earth": 0.6, "hv_chunk_coal": 0.6, "hv_chunk_frost": 0.6, "hv_hill": 0.9}
def chunk(m):
    R, c, r = start("chunk", 1.0, 5, 512 if m == "frost" else 256); b = R.bone("fly", "facing", (0, 0, 0)); t = R.bone("turn", b, (0, 0, 0)); K_ = MAT[m]
    for i in range(6): a = i * 1.05; blob(R, t, (5 * math.cos(a) * (i > 0), 5 * math.sin(a * 1.7) * (i > 0), 5 * math.sin(a) * (i > 0)), tuple(r.uniform(9, 14, 3)), K_["slab"][i % 3], rot=tuple(r.uniform(-40, 40, 3)))
    if m == "earth": R.cube(t, (-7, 6, -7), (14, 4, 14), "turf"); [R.tail([f"rt{i}_{j}" for j in range(2)], t, (6 * math.cos(i * 1.6), -7, 6 * math.sin(i * 1.6)), (0.4 * math.cos(i * 1.6), -1, 0.4 * math.sin(i * 1.6)), (5, 5), (1.8, 0.8), (1.8, 0.8), "root") for i in range(4)]
    elif m == "frost": boulder(R, t, r, 0, 1.0)
    else: [blob(R, t, tuple(r.uniform(-6, 6, 3)), (5, 5, 5), "glow", rot=tuple(r.uniform(0, 60, 3))) for _ in range(4)]
    c.key("turn", (0, (0, 0, 0)), (1.0, (560, 0, 130), "l")); return R, c
def hill():
    R, c, r = start("hill", 1.2, 6, 512); b = R.bone("fly", "facing", (0, 0, 0)); t = R.bone("turn", b, (0, 0, 0)); blob(R, t, (0, 0, 0), (52, 34, 46), "soil"); blob(R, t, (0, 16, 0), (46, 12, 40), "turf"); blob(R, t, (-8, 23, 4), (26, 8, 22), "turf")
    for i in range(12): a = i * 0.9; blob(R, t, (23 * math.cos(a), -6 - 9 * (i % 3), 20 * math.sin(a)), tuple(r.uniform(10, 18, 3)), "rock" if i % 2 else "rockD", rot=tuple(r.uniform(-30, 30, 3)))
    R.cube(t, (-11, 24, 1), (6, 14, 6), "bark")
    for j, (w, h) in enumerate(((30, 10), (24, 10), (17, 9), (10, 9))): y = 36 + 8 * j; [R.cube(t, (-8 - w / 2, y, 4 - w / 2), (w, h, w), "pine" if (j + q) % 2 else "pineL", rot=(0, 45 * q + 11 * j, 0), pivot=(-8, y, 4)) for q in (0, 1)]
    for i in range(6): a = i * 1.05; R.tail([f"rt{i}_{j}" for j in range(3)], t, (18 * math.cos(a), -15, 16 * math.sin(a)), (0.4 * math.cos(a), -1, 0.4 * math.sin(a)), (9, 9, 8), (3.4, 1.4), (3.4, 1.4), "root")
    c.key("turn", (0, (-14, 0, 0)), (1.2, (96, 20, 24), "i")); return R, c
def breath():
    """Out of its front for 1.7 s: tongues of fire and burning coal, falling where they fall. It turns as it does."""
    L = 2.4; R, c, r = start("breath", L, 8, 1024); T = R.bone("turn", "facing", (0, 0, 0)); c.key("turn", (0, (0, 30, 0)), (0.1, (0, 32, 0)), (1.7, (0, -32, 0)), (L, (0, -32, 0))); n = 0
    for w in range(4):
        for i in range(18):
            t0 = 0.40 * w + 0.40 * i / 18 + r.uniform(0, 0.03); T_ = r.uniform(0.32, 0.42); far = r.uniform(80, 118); a = math.radians(r.uniform(-24, 24)); p = (0, 34, -12); dx, dz = far * math.sin(a), -far * math.cos(a) + 12; b = R.bone(f"b{n}", T, p, (0, math.degrees(-a), 0)); hot = i % 5
            if hot: h = r.uniform(34, 50); w_ = r.uniform(17, 25); [R.cube(b, (-w_ / 2, 33.8, -12 - h * 0.35), (w_, 0.4, h), "glow", rot=(0, 0, 90 * q + 25 * i), pivot=(0, 34, -12), art=tongue(n * 3 + q)) for q in range(2)]
            else: blob(R, b, p, tuple(r.uniform(6, 9, 3)), "coal")
            up = r.uniform(0, 16); ks = [(0, (0, -80, 40), "l"), (max(0.001, t0 - 0.002), (0, -80, 40), "l"), (t0, (0, 0, 8), "l")] + [(t0 + T_ * u, (dx * u, up * 4 * u * (1 - u) - 34 * u ** 1.7, dz * u), "l") for u in (0.25, 0.5, 0.75, 1.0)]; ks += [(min(L, t0 + T_ + 0.16), (dx * 1.06, -62, dz * 1.06), "l")]; c.key(f"b{n}.p", *ks); c.key(f"b{n}", (0, (0, 0, 0)), (t0, (0, 0, 0)), (t0 + T_, (38 if hot else 300, 0, 0), "i"), (L, (38 if hot else 300, 0, 0))); n += 1
    for i in range(9): a = math.radians(38 - 9.5 * i); slab(R, c, r, 100 + i, 92 * math.sin(a), -92 * math.cos(a), -math.degrees(a) + 180, r.uniform(11, 16), r.uniform(5, 9), 6, 0.35 + 0.17 * i, 24, MAT["coal"], L, 2.05)
    return R, c
def prop():
    """Grit rains on the place first; two timbers and the roof they held at 0.8 s. Size 1: 2.4 blocks."""
    L = 2.3; H = 0.8; R, c, r = start("prop", L, 9, 512); m = dict(slab=("coalD", "rockD", "coal"), top="rockD", bit=("coalD", "rockD", "barkL"))
    for i in range(26): a = r.uniform(0, 6.28); q = 36 * math.sqrt(r.uniform(0.1, 1)); x, z = q * math.sin(a), q * math.cos(a); t = 0.018 * i; b = R.bone(f"q{i}", "facing", (x, 0, z)); s = r.uniform(2.4, 4.6); R.cube(b, (x - s / 2, 0, z - s / 2), (s, s, s), "rockD"); c.key(f"q{i}.p", (0, (0, 130, 0), "l"), (t, (0, 130, 0), "l"), (t + 0.34, (0, 0, 0), "i"), (1.7, (0, 0, 0)), (L, (0, -6, 0)))
    for i, (x, z, yw, tl) in enumerate(((-10, 4, 20, 14), (11, -7, 100, -17))): y_ = R.bone(f"by{i}", "facing", (x, 0, z), (0, yw, 0)); b = R.bone(f"beam{i}", y_, (x, 0, z)); round_(R, b, (x, 30, z), 5.5, 74, "bark"); [round_(R, b, (x, y, z), 6.1, 3, "iron") for y in (8, 52)]; c.key(f"beam{i}.p", (0, (0, 210, 0), "l"), (H - 0.36, (0, 190, 0), "l"), (H + 0.03 * i, (0, -8, 0), "i"), (1.6, (0, -8, 0)), (L, (0, -88, 0), "i")); c.key(f"beam{i}", (0, (tl * 2.4, 0, 0)), (H + 0.03 * i, (tl, 0, 0), "i"), (H + 0.10, (tl * 1.25, 0, 0), "o"), (H + 0.22, (tl, 0, 0)), (L, (tl, 0, 0)))
    for i in range(6): a = i * 1.05 + 0.4; x, z = 21 * math.cos(a), 21 * math.sin(a); b = R.bone(f"r{i}", "facing", (x, 0, z)); blob(R, b, (x, 5, z), tuple(r.uniform(10, 17, 3)), "coalD" if i % 2 else "rockD", rot=tuple(r.uniform(-20, 20, 3))); t = H + r.uniform(-0.02, 0.05); c.key(f"r{i}.p", (0, (0, 200, 0), "l"), (t - 0.34, (0, 180, 0), "l"), (t, (0, 0, 0), "i"), (t + 0.09, (0, 3, 0), "o"), (t + 0.17, (0, 0, 0), "i"), (1.6, (0, 0, 0)), (L, (0, -20, 0), "i")); c.key(f"r{i}", (0, tuple(r.uniform(-200, 200, 3))), (t, (0, 0, 0), "l"), (L, (0, 0, 0)))
    for i in range(10): a = r.uniform(0, 6.28); v = r.uniform(40, 90); clod(R, c, r, i, (14 * math.sin(a), 1, 14 * math.cos(a)), (v * math.sin(a), r.uniform(60, 120), v * math.cos(a)), H + 0.01, r.uniform(3, 6), m, L)
    return R, c
def boulder(R, b, r, y, k):
    """A piece of a mountain: stone, with last winter still lying on it."""
    for i in range(7): a = i * 0.9; q = 7 * k * (i > 0); blob(R, b, (q * math.cos(a), y + 4 * k * math.sin(a * 1.7) * (i > 0), q * math.sin(a)), tuple(r.uniform(12, 18, 3) * k), "peak" if i % 2 else "peakD", rot=tuple(r.uniform(-28, 28, 3)))
    blob(R, b, (1, y + 10.5 * k, 0), (17 * k, 5 * k, 15 * k), "snow", rot=(6, 20, -5)); blob(R, b, (-7 * k, y + 8 * k, 5 * k), (10 * k, 5 * k, 10 * k), "snow", rot=(-14, 10, 16))
def rock():
    L = 12.0; R, c, r = start("rock", L, 5, 512); b = R.bone("b", "facing", (0, 0, 0)); boulder(R, b, r, 13, 1.5); c.key("b.p", (0, (0, 6, 0)), (0.12, (0, -2, 0), "i"), (0.2, (0, 0, 0)), (11.4, (0, 0, 0)), (L, (0, -46, 0), "i")); c.key("b", (0, (-9, 0, 6)), (0.16, (3, 0, -2)), (0.3, (0, 0, 0)), (L, (0, 0, 0))); return R, c
def spires():
    L = 8.0; H = 0.5; R, c, r = start("spire", L, 12, 512)
    for i in range(8):
        a = i * 2.399; q = 0 if i == 0 else r.uniform(11, 17); d = (0.30 * math.sin(a) * (i > 0), 1, 0.30 * math.cos(a) * (i > 0)); h = 66 if i == 0 else r.uniform(26, 46); b = R.bone(f"b{i}", "facing", (0, 0, 0)); p = (q * math.sin(a), -5, q * math.cos(a)); BB.spire(R, b, p, d, h, 17 if i == 0 else r.uniform(9, 12), ("cry", "cryL", "cryD")[i % 3], 4); low = -(h + 14); t = H + 0.012 * i
        c.key(f"b{i}.p", (0, (0, low, 0)), (0.10 + 0.02 * i, (0, low + 16 + 0.36 * h, 0), "o"), (t - 0.08, (0, low + 12 + 0.36 * h, 0)), (t + 0.05, (0, 5, 0), "i"), (t + 0.14, (0, 0, 0)), (L - 0.4, (0, 0, 0)), (L, (0, low, 0), "i"))
    for i in range(9): a = r.uniform(0, 6.28); v = r.uniform(40, 90); clod(R, c, r, i, (16 * math.sin(a), 1, 16 * math.cos(a)), (v * math.sin(a), r.uniform(80, 130), v * math.cos(a)), H, r.uniform(3, 5), MAT["crystal"], 2.0)
    return R, c
def shatter():
    """Whole at 0, flying at once: long splinters, the bigger ones slower, and stumps that go on standing a while."""
    L = 1.8; R, c, r = start("shatter", L, 13, 512); n = 0
    for i in range(32):
        a = r.uniform(0, 6.28); y = r.uniform(6, 62); w = r.uniform(6, 12) * (1.15 - y / 130); q = 17 * (1 - y / 75) * math.sqrt(r.uniform(0, 1)); p = (q * math.sin(a), y, q * math.cos(a)); b = R.bone(f"k{i}", "facing", p, tuple(r.uniform(-60, 60, 3))); h = w * r.uniform(1.6, 2.8); R.curve(b, (p[0], p[1] - h / 2, p[2]), (0, 0, 0), 2, h * 0.55, w, w * 0.4, (0, 0, 0), ("cryL", "cry", "cryL", "cryD")[i % 4])
        v = r.uniform(70, 170) * (1.3 - w / 18); vy = r.uniform(10, 95); g = 260; T = (vy + math.sqrt(vy * vy + 2 * g * y)) / g; ks = [(0, (0, 0, 0), "l")] + [(T * u, (v * math.sin(a) * T * u, vy * T * u - g * (T * u) ** 2 / 2, v * math.cos(a) * T * u), "l") for u in (0.2, 0.4, 0.6, 0.8, 1)]; e = ks[-1][1]; ks += [(max(1.4, T + 0.05), e, "l"), (L, (e[0], e[1] - 14, e[2]), "i")]; c.key(f"k{i}.p", *ks); s = r.uniform(-420, 420, 3) * T; c.key(f"k{i}", (0, (0, 0, 0)), (T, tuple(s), "l"), (L, tuple(s)))
    for i in range(7): a = i * 0.9; slab(R, c, r, i, 13 * math.sin(a), -13 * math.cos(a), -math.degrees(a) + 180, r.uniform(8, 12), r.uniform(6, 12), 8, 0.0, r.uniform(20, 40), MAT["crystal"], L, 1.3)
    return R, c
def draw():
    """Grit and splinters off the ground in front, faster the nearer they come, into the dark of it."""
    L = 1.15; R, c, r = start("draw", L, 14, 256)
    for i in range(34):
        a = math.radians(r.uniform(-34, 34)); far = r.uniform(95, 150); t0 = 0.75 * i / 34; T = r.uniform(0.30, 0.38); p = (0, 44, -16); b = R.bone(f"k{i}", "facing", p, (0, math.degrees(-a), 0)); w = r.uniform(1.8, 3.6); R.cube(b, (-w / 2, 44 - w / 2, -16 - w * 2.4), (w, w, w * 4.8), ("cryL", "cry", "cryD", "tombD")[i % 4]); q = A(far * math.sin(a), -42, -far * math.cos(a) + 16); h = r.uniform(4, 30)
        c.key(f"k{i}.p", (0, (0, -90, 0), "l"), (max(0.001, t0 - 0.002), (q[0], -90, q[2]), "l"), (t0, tuple(q), "l"), *[(t0 + T * u, (q[0] * (1 - u ** 1.8), q[1] * (1 - u ** 1.8) + h * math.sin(u * math.pi), q[2] * (1 - u ** 1.8)), "l") for u in (0.25, 0.5, 0.75, 1)], (min(L, t0 + T + 0.02), (0, 0, 14), "l"), (L, (0, 0, 14)))
    return R, c
def aval():
    L = 2.3; far = 240; R, c, r = start("aval", L, 15, 1024); at = lambda z: 0.9 * (abs(z) / far); n = 0; m = MAT["frost"]
    for i in range(30):                                                                        # (the head of it: lumps going over and over each other)
        lag = r.uniform(0, 0.20); x = r.uniform(-38, 38); s = r.uniform(19, 31) * (1 - 0.25 * abs(x) / 38); hi = r.uniform(12, 54) * (1 - 0.4 * abs(x) / 38); b = R.bone(f"h{i}", "facing", (x, 0, 0)); blob(R, b, (x, 0, 0), (s, s * 0.86, s), "snow" if i % 5 else "peakD", rot=tuple(r.uniform(-30, 30, 3))); ks = [(0, (0, -30, -12), "l"), (0.02 + lag, (0, -16, -14), "l")]; ph = r.uniform(0, 6.28)
        for k in range(1, 10): u = k / 9; t = 0.02 + lag + (0.94 - lag * 0.45) * u; g = min(1, u * 4) * (1 - 0.55 * u ** 4); ks.append((t, (r.uniform(-2, 2) + x * 0.12 * u, hi * g + 7 * g * math.sin(ph + k * 1.7), -14 - (far - 14) * u + 8 * math.cos(ph + k * 1.7)), "l"))
        e = ks[-1][1]; ks += [(ks[-1][0] + 0.16, (e[0], 2, e[2] - r.uniform(4, 16)), "o"), (1.8, (e[0], 2, e[2] - 10)), (L, (e[0], -24, e[2] - 10), "i")]; c.key(f"h{i}.p", *ks); c.key(f"h{i}", (0, (0, 0, 0)), (1.1, (-620, 0, 0), "o"), (L, (-620, 0, 0)))
    for i in range(24): z = -r.uniform(20, far - 10); s = r.choice((-1, 1)); clod(R, c, r, i, (r.uniform(-34, 34), 18, z), (s * r.uniform(20, 80), r.uniform(60, 130), -r.uniform(60, 150)), at(z) + 0.02, r.uniform(4, 9), dict(bit=("snow", "snow", "ice")), L)
    for i in range(13):                                                                        # (what it leaves behind it)
        z = -16 - 17.5 * i
        for q in (-1, 0, 1): x = q * r.uniform(20, 28) + r.uniform(-4, 4); b = R.bone(f"b{n}", "facing", (x, 0, z), (0, r.uniform(-30, 30), 0)); h = r.uniform(7, 13); blob(R, b, (x, 0, z), (r.uniform(22, 32), h * 2, r.uniform(20, 26)), "snow", rot=(r.uniform(-8, 8), 0, r.uniform(-8, 8))); t = at(z) + 0.10; e = 1.5 + 0.03 * i; c.key(f"b{n}.p", (0, (0, -26, 0)), (t, (0, -26, 0)), (t + 0.14, (0, 2, 0), "o"), (t + 0.25, (0, 0, 0)), (e, (0, 0, 0)), (min(L, e + 0.45), (0, -26, 0), "i"), (L, (0, -26, 0))); n += 1
    b = R.bone("tree", "facing", (12, 0, 0)); R.cube(b, (10.5, -16, -1.5), (3, 30, 3), "bark"); [R.cube(b, (12 - w / 2, -4 + 9 * j, -w / 2), (w, 9, w), "pine" if j % 2 else "pineL", rot=(0, 45 * (j % 2), 0), pivot=(12, 0, 0)) for j, w in enumerate((22, 17, 12, 7))]; c.key("tree.p", (0, (0, -50, -30), "l"), (0.22, (0, -40, -70), "l"), (0.45, (2, 34, -120), "o"), (0.75, (-4, 40, -185), "l"), (1.0, (-6, 8, -225), "i"), (1.7, (-6, 8, -225)), (L, (-6, -40, -225), "i")); c.key("tree", (0, (0, 0, 0)), (0.22, (-40, 0, 20), "l"), (1.0, (-460, 30, 60), "l"), (L, (-460, 30, 60))); return R, c
MODELS = {**{f"hv_crack_{m}": (lambda m=m: crack(m)) for m in MAT}, **{f"hv_burst_{m}": (lambda m=m: burst(m)) for m in MAT}, "hv_ring_clay": lambda: ring("clay"), **{f"hv_sweep_{m}_{s}": (lambda m=m, s=s: sweep(m, s)) for m in MAT for s in "rl"}, "hv_chunk_earth": lambda: chunk("earth"), "hv_chunk_coal": lambda: chunk("coal"), "hv_chunk_frost": lambda: chunk("frost"), "hv_spire": spires, "hv_shatter": shatter, "hv_draw": draw, "hv_aval": aval, "hv_rock": rock, "hv_hill": hill, "hv_breath": breath, "hv_prop": prop}

def write(rp, bp, bw_rp, bw_bp):
    load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); n = {}
    def save(o, *p): f = os.path.join(*p); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(o, open(f, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    for name, make in MODELS.items():
        R, c = make(); geo = R.build(f"geometry.bw.{name}", os.path.join(rp, "textures", "entity", f"bw_{name}.png"), (60, 40)); an = c.json(1.5); an["loop"] = "hold_on_last_frame"; an["bones"]["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}
        if name in FLY:
            t = f"math.clamp(query.life_time / {FLY[name]}, 0, 1)"; s = "math.max(query.property('bw:size'), 0.1)"; hi = 26 if name == "hv_hill" else 34; an["bones"]["fly"] = {"position": [0, f"({'78' if name != 'hv_hill' else '104'} * (1 - {t}) + {hi} * 4 * {t} * (1 - {t})) / {s}", f"-16 * query.property('bw:pitch') * {t} / {s}"]}
        save(geo, rp, "models", "entity", f"bw_{name}.geo.json"); save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": an}}, rp, "animations", f"bw_{name}.animation.json")
        e = json.loads(json.dumps(load(bw_rp, "entity", "bw_flow_river.entity.json")).replace("flow_river", name)); d = e["minecraft:client_entity"]["description"]; d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x]; d["textures"] = {"default": f"textures/entity/bw_{name}"}; save(e, rp, "entity", f"bw_{name}.entity.json")
        save({"format_version": "1.8.0", "render_controllers": {f"controller.render.bw.{name}": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], **({"ignore_lighting": True} if name in ("hv_breath", "hv_chunk_coal") else {})}}}, rp, "render_controllers", f"bw_{name}.render_controllers.json")
        b = json.loads(json.dumps(load(bw_bp, "entities", "flow_river.json")).replace("flow_river", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = round(c.L + 0.15, 2); save(b, bp, "entities", f"bw_{name}.json"); n[name] = (len(R.bones), R.count)
    return n
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; want = sys.argv[2:] or [k for k in MODELS if "_l" != k[-2:]]; os.makedirs(out, exist_ok=True); rows = []
    LOOK = {"crack": ((0.06, 0.14, 0.4, 1.6), 1.5, (0, 14, -78)), "burst": ((0.05, 0.12, 0.4, 1.6), 2.1, (0, 14, 0)), "ring": ((0.1, 0.25, 0.42, 0.7), 1.0, (0, 6, 0)), "sweep": ((0.1, 0.2, 0.35, 0.6), 1.5, (0, 14, -40)), "chunk": ((0.0, 0.2, 0.4, 0.6), 5, (0, 0, 0)), "hill": ((0.0, 0.3, 0.6, 0.9), 1.9, (0, 10, 0)), "breath": ((0.15, 0.6, 1.2, 2.0), 1.5, (0, 22, -55)), "spire": ((0.3, 0.5, 0.7, 3.0), 2.6, (0, 30, 0)), "shatter": ((0.0, 0.1, 0.3, 0.8), 1.9, (0, 26, 0)), "draw": ((0.2, 0.4, 0.6, 0.9), 1.5, (0, 28, -70)), "aval": ((0.25, 0.5, 0.85, 1.4), 0.95, (0, 20, -130)), "rock": ((0.0, 0.3, 5.0, 11.8), 3.6, (0, 16, 0)), "prop": ((0.35, 0.7, 0.86, 1.6), 1.5, (0, 45, 0))}
    for nm in want:
        R, c = MODELS[nm](); g = R.build("geometry.x", f"{out}/{nm}.png", (60, 40))["minecraft:geometry"][0]; im = Image.open(f"{out}/{nm}.png"); ts, sc, ce = LOOK[nm.split("_")[1]]; print(nm, len(R.bones), "bones", R.count, "cubes", round(R.used, 2), len(json.dumps(c.json(1.5))) // 1000, "KB")
        for t in ts: p = c.pose(t); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos); up = P[..., 1].mean(1) > (-0.5 if len(ts) and nm not in ("hv_hill",) and "chunk" not in nm else -999); P, U, L = P[up], U[up], L[up]; rows.append(G.label(G.shot(P, U, L, im, im.size, yaw=35, pitch=20, size=(300, 230), scale=sc, centre=ce, ss=1), f"{nm} {t}", 12))
    G.cells(rows, 8).save(f"{out}/fx.png")
