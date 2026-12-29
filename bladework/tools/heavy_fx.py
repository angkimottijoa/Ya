"""What the heavy three break the ground with (docs/arcania/boss_redesign.md, 강타). All of it is ground, coal and timber: it comes up, stands, and goes back down; nothing shrinks away.

  crack   the line a blow opens: slabs heaved up on either hand of it          burst   the same all round a landing
  ring    the ground jumping outward from a drum beat, low enough to leap      sweep   what a swing tears loose and throws (r, l: the hand it began on)
  chunk   thrown: flies bw:pitch blocks in 0.6 s                               hill    the hill, thrown: 0.9 s
  breath  the furnace emptied forward, turning from its left to its right      prop    the mine coming down on one spot: pebbles first, timber at 0.8 s

and for the coffin and the mountain king (tools/colossi.py):
  spire   grit, then crystal shot up as high as two men at 0.5 s; it stands until something breaks it     shatter  that breaking
  draw    what the open coffin breathes in                                      aval    a slope let go: fifteen blocks in 0.9 s, six wide
  rock    what he threw, left lying: something to stand behind

and for those out of doors (tools/warlords.py, tools/taowu.py):
  pillar  what the iceberg leaves standing      floe    a sixth of a sheet of ice: laid at once, breaks at 1.1 s
  plate   molten ground rising in one place at 0.5 s     inner outer  the same in a ring near him, and one further off, at 0.7 s
  bomb    a lit one, on the ground              furrow  what a charge ploughs, fifteen blocks in 0.7 s; it goes off at 1.5 s
  quills  the hedge of it, let go               prow    the ground thrown aside in front of it (it is carried along)
  gore    tusks out of the ground, one great pair after another, outward

and for those who do not stop (tools/flurry.py, tools/hound.py):
  fan     five knives, eleven blocks in 0.35 s; they stay in the ground       sack    one of three, that he may or may not be in
  bone    one of his own, lying there          chunk_bone  the same, kicked    pup     one of the litter, thirteen blocks in a second
  bite    where the jaws met: two rows of teeth left standing in the ground    shot    flash, wadding, and the ball itself: sixteen blocks in 0.2 s
  wingbone  one of seven, down at 0.8 s and left standing      judge   the same, going off as light
  spears host steed   the drowned army      hoof moon thicket   the stag      needles needlefall gust   the winged tiger
  jet geyser wave spill   the lake      rank rankfall march   the clay soldiers      arrow bolt roots skyfall   what she shoots
  shard   a piece of the country, down at 0.8 s     pour   the same, everywhere but beside him     visage   a face broken off     scenery   the world standing about in pieces
  volley  a broadside coming down at 0.9 s in a row across, with one place in the middle where nothing falls

  shoots palisade arm chunk_grove   the bear's bamboo      disc wheel bellow   the lion's plates, and his voice

  cog greatcog steam cogs   the giant's wheels, and what drives them      foam pincer timbers   the crab's froth, the claw from below, the wreck of its wreck

    python3 tools/heavy_fx.py out_dir [names]"""
import json, math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, heavies as HV
from bosskit import A, Rig, Clip
from bigbody import blob, round_
import flurry as FL, hound as HD, oath as OA, pierce as PI, lancers as LC, wardens as WD, bulwarks as BW
PAL = {**HD.PAL, **OA.PAL, **PI.PAL, **LC.PAL, **WD.PAL, **HV.PAL, **{k: BW.PAL[k] for k in BW.PAL if k not in WD.PAL}}
MAT = {"works": dict(slab=("rockD", "brzD", "soil"), top="brzL", bit=("cog", "stl", "brzL")), "wreck": dict(slab=("hul", "hulD", "soil"), top="hulL", bit=("hulL", "cor", "frt")), "grove": dict(slab=("soil", "rockD", "soil"), top="moss", bit=("bam", "bamO", "blf")), "mail": dict(slab=("rockD", "soil", "rock"), top="blk", bit=("blkL", "gild", "blk")), "tide": dict(slab=("barn2", "verdD", "soil"), top="verd", bit=("barn2", "coral", "verdL")), "night": dict(slab=("nightD", "rockD", "nightR"), top="moon", bit=("moon", "halo", "moonD")), "thorn": dict(slab=("soil", "rockD", "leatherD"), top="quill", bit=("quillL", "quill", "fthR")), "mere": dict(slab=("wat", "watD", "wat"), top="foam", bit=("foam", "watL", "wat")), "fired": dict(slab=("clay", "clayD", "clayL"), top="clayD", bit=("clayL", "clay", "pigR")), "root": dict(slab=("woodD", "soil", "wood"), top="moss", bit=("leaf", "leafA", "wood")), "chaos": dict(slab=("wall", "rock", "soil"), top="turf", bit=("roof", "sky", "rockD", "ochre")), "earth": dict(slab=("soil", "rock", "rockD"), top="turf", bit=("soil", "rock", "root")), "coal": dict(slab=("coal", "coalD", "coal"), top="ember", bit=("coal", "ember", "glow")), "clay": dict(slab=("leather", "leatherD", "rockD"), top="leather", bit=("leather", "rockD", "leatherD")),
       "crystal": dict(slab=("cry", "cryD", "tombD"), top="cryL", bit=("cry", "cryL", "cryD")), "frost": dict(slab=("peak", "peakD", "ice"), top="snow", bit=("snow", "peak", "ice")),
       "berg": dict(slab=("berg", "bergD", "berg"), top="bergL", bit=("bergL", "berg", "snow")), "lava": dict(slab=("crust", "crustD", "basalt"), top="molten", bit=("crust", "molten", "hot")), "wood": dict(slab=("oak", "oakD", "oak"), top="ironD", bit=("oak", "oakD", "iron")), "fury": dict(slab=("rockD", "crustD", "soil"), top="scar", bit=("rockD", "scar", "maneL")),
       "road": dict(slab=("leather", "soil", "rockD"), top="soil", bit=("hot", "leather", "steel")), "loot": dict(slab=("oak", "leather", "brass"), top="coin", bit=("coin", "brassL", "coin")), "marrow": dict(slab=("bn", "bnD", "soil"), top="bnL", bit=("bnL", "bn", "bnD")), "vow": dict(slab=("mar", "marD", "marL"), top="gilt", bit=("lumen", "marL", "gilt")), "deck": dict(slab=("oak", "oakD", "peg"), top="rope", bit=("oak", "ember", "ironD"))}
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
FLY = {"hv_chunk_grove": 0.6, "hv_chunk_earth": 0.6, "hv_chunk_coal": 0.6, "hv_chunk_frost": 0.6, "hv_hill": 0.9, "hv_chunk_bomb": 0.6, "hv_chunk_fury": 0.6, "hv_chunk_bone": 0.6, "hv_chunk_foam": 0.6}
def chunk(m):
    R, c, r = start("chunk", 1.0, 5, 512 if m == "frost" else 256); b = R.bone("fly", "facing", (0, 0, 0)); t = R.bone("turn", b, (0, 0, 0)); K_ = MAT[m]
    for i in range(6): a = i * 1.05; blob(R, t, (5 * math.cos(a) * (i > 0), 5 * math.sin(a * 1.7) * (i > 0), 5 * math.sin(a) * (i > 0)), tuple(r.uniform(9, 14, 3)), K_["slab"][i % 3], rot=tuple(r.uniform(-40, 40, 3)))
    if m == "earth": R.cube(t, (-7, 6, -7), (14, 4, 14), "turf"); [R.tail([f"rt{i}_{j}" for j in range(2)], t, (6 * math.cos(i * 1.6), -7, 6 * math.sin(i * 1.6)), (0.4 * math.cos(i * 1.6), -1, 0.4 * math.sin(i * 1.6)), (5, 5), (1.8, 0.8), (1.8, 0.8), "root") for i in range(4)]
    elif m == "frost": boulder(R, t, r, 0, 1.0)
    elif m == "fury": [blob(R, t, tuple(r.uniform(-12, 12, 3)), tuple(r.uniform(13, 21, 3)), ("rockD", "soil", "rockD")[i % 3], rot=tuple(r.uniform(-40, 40, 3))) for i in range(7)]; [R.cube(t, tuple(r.uniform(-16, 10, 3)), (9, 2, 2), "scar", rot=tuple(r.uniform(-60, 60, 3)), pivot=(0, 0, 0)) for i in range(7)]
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
def sprung(c, n, p0, t, L, stay, up=1.8, gone=0.4): """Under the ground; out of it at t, a little too far; back at stay."""; return c.key(n + ".p", (0, (0, p0, 0)), (t, (0, p0, 0)), (t + 0.09, (0, up, 0), "o"), (t + 0.18, (0, 0, 0)), (stay, (0, 0, 0)), (min(L, stay + gone), (0, p0, 0), "i"), (L, (0, p0, 0)))
def pillar():
    L = 13.0; R, c, r = start("pillar", L, 21, 512); b = R.bone("b", "facing", (0, 0, 0)); blob(R, b, (0, 16, 0), (22, 44, 22), "berg", rot=(0, 20, 0)); blob(R, b, (3, 36, 1), (16, 28, 15), "bergL", rot=(4, 50, -5)); blob(R, b, (-5, 24, -4), (13, 34, 13), "bergD", rot=(-4, 10, 6)); BB.spire(R, b, (1, 44, 0), (0.1, 1, 0.05), 30, 11, "bergL", 3); blob(R, b, (4, 51, 1), (13, 4, 12), "snow", rot=(5, 0, -4))
    for i in range(7): a = i * 0.9; BB.spire(R, b, (11 * math.sin(a), -2, 11 * math.cos(a)), (0.55 * math.sin(a), 1, 0.55 * math.cos(a)), r.uniform(18, 32), 8, ("berg", "bergD", "bergL")[i % 3], 3)
    sprung(c, "b", -86, 0.0, L, L - 0.5, 4, 0.5); [clod(R, c, r, i, (10 * math.sin(i), 1, 10 * math.cos(i)), (r.uniform(-70, 70), r.uniform(80, 140), r.uniform(-70, 70)), 0.02, r.uniform(3, 6), MAT["berg"], 2.0) for i in range(8)]; return R, c
def floe():
    """Sixty degrees of it, nine and a half blocks out. White lines run through it; it lifts; it goes."""
    L = 2.3; H = 1.1; R, c, r = start("floe", L, 22, 1024); n = 0; m = MAT["berg"]
    for ri, (r0, r1, k) in enumerate(((18, 48, 2), (48, 84, 3), (84, 120, 4), (120, 154, 5))):
        for i in range(k):
            a = math.radians(-30 + 60 * (i + 0.5) / k); rad = (r0 + r1) / 2; w = 2 * rad * math.tan(math.radians(30 / k)) * 1.0; d = r1 - r0; x, z = rad * math.sin(a), -rad * math.cos(a); y_ = R.bone(f"y{n}", "facing", (x, 0, z), (0, math.degrees(-a), 0)); b = R.bone(f"f{n}", y_, (x, 0, z)); h = r.uniform(3.4, 5.0); R.cube(b, (x - w / 2, -3, z - d / 2), (w - 0.8, h + 3, d - 0.8), ("berg", "bergL", "bergD")[int(r.integers(3))]); R.cube(b, (x - w * 0.3, h - 0.5, z - d * 0.36), (w * 0.55, 1.4, d * 0.5), "snow", rot=(0, r.uniform(-20, 20), 0), pivot=(x, h, z)); t = 0.03 * ri + r.uniform(0, 0.04); e = H + 0.02 * ri; u = r.uniform(-1, 1, 3); T = r.uniform(0.45, 0.6); j = lambda q: tuple(u * [2.2, 0, 2.2] * q)
            c.key(f"f{n}.p", (0, (0, -11, 0)), (t, (0, -11, 0)), (t + 0.12, (0, 0.8, 0), "o"), (t + 0.2, (0, 0, 0)), (0.66, (0, 0, 0)), (0.8, (0, 1.2, 0)), (e - 0.12, (0, 0.4, 0)), (e, (0, 3, 0), "l"), (e + T * 0.45, (u[0] * 8, r.uniform(24, 44), -r.uniform(2, 12)), "o"), (e + T, (u[0] * 14, -3, -r.uniform(6, 16)), "i"), (1.95, (u[0] * 14, -3, -10)), (L, (u[0] * 14, -22, -10), "i")); s = r.uniform(-1, 1, 3) * [150, 60, 150]; c.key(f"f{n}", (0, (0, 0, 0)), (0.66, (0, 0, 0)), (0.76, j(1), "l"), (0.86, j(-1.3), "l"), (0.95, j(1.6), "l"), (e, j(-2), "l"), (e + T, tuple(s), "l"), (L, tuple(s))); n += 1
    for i in range(12): a = math.radians(r.uniform(-28, 28)); rad = r.uniform(30, 140); clod(R, c, r, i, (rad * math.sin(a), 2, -rad * math.cos(a)), (r.uniform(-50, 50), r.uniform(110, 190), r.uniform(-50, 50)), H + 0.02, r.uniform(4, 8), m, L)
    for i in range(6): a = math.radians(-25 + 10 * i); rad = 50 + 17 * (i % 4) + 10 * i % 40; x, z = rad * math.sin(a), -rad * math.cos(a); b = R.bone(f"s{i}", "facing", (x, 0, z)); BB.spire(R, b, (x, -4, z), (0.25 * u[0], 1, -0.3), r.uniform(34, 52), 10, ("bergL", "berg")[i % 2], 3); sprung(c, f"s{i}", -64, H, L, H + 0.55, 3, 0.45)
    return R, c
def upthrust(R, c, r, k, x, z, H, L, s=1.0, stay=0.65):
    """A plug of basalt with what is under it running down it: it shows its head first."""
    b = R.bone(f"u{k}", "facing", (x, 0, z), (0, r.uniform(0, 60), 0)); h = r.uniform(26, 36) * s; w = 15 * s; round_(R, b, (x, h / 2 - 6, z), w * 0.5, h + 12, ("basalt", "crust")[k % 2]); R.cube(b, (x - w * 0.40, h - 0.8, z - w * 0.40), (w * 0.8, 2.6, w * 0.8), "hot"); [R.cube(b, (x + w * 0.44 * math.cos(q) - 1.4 * s, h * (0.25 + 0.12 * (i % 3)), z + w * 0.44 * math.sin(q) - 1.4 * s), (2.8 * s, h * (0.75 - 0.12 * (i % 3)), 2.8 * s), "molten") for i, q in enumerate(np.arange(5) * 1.257)]; low = -(h + 10); t = H + r.uniform(-0.01, 0.03)
    c.key(f"u{k}.p", (0, (0, low, 0)), (0.05, (0, low, 0)), (0.20, (0, -h + 1.0, 0), "o"), (t - 0.10, (0, -h + 2.4, 0)), (t + 0.05, (0, 3, 0), "i"), (t + 0.13, (0, 0, 0)), (H + stay, (0, 0, 0)), (min(L, H + stay + 0.45), (0, low, 0), "i"), (L, (0, low, 0)))
def plate():
    L = 1.8; H = 0.5; R, c, r = start("plate", L, 23, 512); [upthrust(R, c, r, i, x, z, H, L, s) for i, (x, z, s) in enumerate(((0, 0, 1.15), (15, 5, 0.85), (-13, 9, 0.8), (4, -15, 0.8), (-12, -9, 0.7), (11, -9, 0.6)))]; [clod(R, c, r, i, (8 * math.sin(i), 4, 8 * math.cos(i)), (r.uniform(-60, 60), r.uniform(110, 180), r.uniform(-60, 60)), H, r.uniform(3, 6), MAT["lava"], L) for i in range(9)]; return R, c
def plates(rings):
    L = 1.9; H = 0.7; R, c, r = start("plates", L, 24, 1024); k = 0
    for rad, n in rings:
        for i in range(n): a = 2 * math.pi * (i + 0.5 * (rad > 100) + r.uniform(-0.12, 0.12)) / n; upthrust(R, c, r, k, rad * math.sin(a), rad * math.cos(a), H + 0.0003 * rad, L, r.uniform(0.95, 1.3), 0.5); k += 1
    [clod(R, c, r, i, (rings[0][0] * math.sin(i), 4, rings[0][0] * math.cos(i)), (r.uniform(-60, 60), r.uniform(110, 190), r.uniform(-60, 60)), H, r.uniform(3, 7), MAT["lava"], L) for i in range(12)]; return R, c
def shell(R, b):
    [round_(R, b, (0, 8, 0), 7.0, h, "ironD", ax, 3) for ax, h in (("y", 9.6), ("x", 9.6), ("z", 9.6))]; round_(R, b, (0, 8, 0), 7.6, 2.0, "iron"); round_(R, b, (0, 16.4, 0), 2.4, 3.6, "iron"); round_(R, b, (0, 19, 0), 0.8, 4, "rope"); R.cube(b, (-1.4, 20.6, -1.4), (2.8, 2.8, 2.8), "hot", rot=(20, 40, 10), pivot=(0, 22, 0)); R.cube(b, (-0.8, 22.6, -0.8), (1.6, 2.6, 1.6), "eyeo", rot=(0, 45, 0), pivot=(0, 22, 0)); [R.cube(b, (2.6 * s - 1, 9, -7.9), (2.0, 2.0, 1.2), "bone") for s in (-1, 1)]; R.cube(b, (-2.6, 5.4, -7.8), (5.2, 1.2, 1.2), "bone")
def bomb():
    """A face painted on it, and it swells as it goes."""
    L = 1.9; R, c, r = start("bomb", L, 25, 256); b = R.bone("b", "facing", (0, 0, 0)); shell(R, b); ks = [(0, (0, 0, 0))]
    for i in range(9): t = 0.1 + 1.6 * (1 - (1 - i / 9) ** 1.5); ks.append((t, (0, 0, (13 - i * 0.6) * (1 if i % 2 else -1)), "io"))
    c.key("b", *ks); c.key("b.p", (0, (0, 6, 0)), (0.08, (0, 0, 0), "i"), (0.16, (0, 2.4, 0), "o"), (0.24, (0, 0, 0), "i"), (L, (0, 0, 0))); return R, c
def chunkbomb(): R, c, r = start("chunkbomb", 1.0, 5, 256); b = R.bone("fly", "facing", (0, 0, 0)); t = R.bone("turn", b, (0, 8, 0)); shell(R, t); c.key("turn", (0, (0, 0, 0)), (1.0, (620, 0, 80), "l")); return R, c
def furrow():
    """Ploughed behind it as it goes, each side turned over outward; what is in the trench is not out yet, and then it is."""
    L = 2.4; H = 1.5; far = 236; R, c, r = start("furrow", L, 26, 1024); n = 0; m = MAT["fury"]
    for i in range(16):
        z = -(8 + 14.6 * i); t = 0.72 * i / 16
        for s in (-1, 1): slab(R, c, r, n, s * r.uniform(13, 18), z + r.uniform(-4, 4), -90 * s + r.uniform(-24, 24), r.uniform(13, 18), r.uniform(9, 17), 6.5, t, r.uniform(34, 56), MAT["earth"], L, 1.7 + 0.014 * i, 0.4); n += 1
        b = R.bone(f"t{i}", "facing", (0, 0, z)); w = r.uniform(7, 10); R.cube(b, (-w / 2, -3, z - 8), (w, 4.2, 16.4), "scar", rot=(0, r.uniform(-9, 9), 0), pivot=(0, 0, z)); c.key(f"t{i}.p", (0, (0, -8, 0)), (t + 0.16, (0, -8, 0)), (t + 0.34, (0, -0.8, 0), "o"), (H - 0.1, (0, 0.6, 0)), (H + 0.1, (0, 1.5, 0)), (1.95, (0, 0, 0)), (L, (0, -8, 0), "i"))
        if i % 2 == 0: b = R.bone(f"h{i}", "facing", (0, 0, z)); d = r.uniform(-0.25, 0.25); BB.spire(R, b, (0, -4, z), (d, 1, -0.35), r.uniform(44, 66), 13, "rockD", 4, twin=False); BB.spire(R, b, (4 * (1 if i % 4 else -1), -4, z + 6), (-d + 0.3, 1, -0.2), r.uniform(28, 40), 9, "scar", 3, twin=False); sprung(c, f"h{i}", -76, H + 0.008 * i, L, H + 0.5, 3, 0.35)
    [clod(R, c, r, i, (r.uniform(-6, 6), 2, -r.uniform(10, far)), (r.uniform(-80, 80), r.uniform(90, 190), r.uniform(-50, 20)), H + 0.02, r.uniform(4, 9), m, L) for i in range(18)]; return R, c
def quills():
    """Out from its back all round, and into the ground, and left there."""
    L = 2.0; R, c, r = start("quills", L, 27, 512); n = 0
    for ri, (rad, k) in enumerate(((44, 12), (74, 17), (103, 22))):
        for i in range(k):
            a = 2 * math.pi * (i + r.uniform(-0.25, 0.25)) / k; q = rad + r.uniform(-9, 9); x, z = q * math.sin(a), -q * math.cos(a); y_ = R.bone(f"y{n}", "facing", (x, 0, z), (0, -math.degrees(a), 0)); b = R.bone(f"q{n}", y_, (x, 0, z)); d = A(0, 1, 0.75 + r.uniform(-0.2, 0.2)); d = d / np.linalg.norm(d); l = r.uniform(24, 36); R.curve(b, (x, -4, z), tuple(K.TT._aim(d)), 3, l / 2.64, 1.8, 4.4, (3, 0, 0), ("mane", "maneD")[n % 2]); R.curve(b, tuple(A(x, -4, z) + d * l * 0.92), tuple(K.TT._aim(d)), 2, l * 0.2, 2.6, 0.7, (4, 0, 0), "maneG"); R.cube(b, (x - 2.6, 0.2, z - 2.6), (5.2, 2.2, 5.2), "rockD", rot=(0, r.uniform(0, 60), 0), pivot=(x, 0, z)); T = 0.14 + 0.09 * ri; back = q - 14
            c.key(f"q{n}.p", (0, (0, 40, back)), (0.02, (0, 44, back), "l"), (T * 0.5, (0, 50, back * 0.5), "l"), (T, (0, 0, 0), "l"), (1.45 + r.uniform(0, 0.15), (0, 0, 0)), (L, (0, -40, 0), "i")); c.key(f"q{n}", (0, (-70, 0, 0)), (T * 0.5, (-50, 0, 0), "l"), (T, (0, 0, 0), "l"), (T + 0.05, (7, 0, 0), "l"), (T + 0.10, (-5, 0, 0), "l"), (T + 0.16, (0, 0, 0), "l"), (L, (0, 0, 0))); n += 1
    return R, c
def prow():
    """Two waves of ground, thrown off to either side, over and over; ahead of them the shape of tusks."""
    L = 1.4; R, c, r = start("prow", L, 28, 512); T = 0.30; n = 0
    for w in range(4):
        for s in (-1, 1):
            for j in range(4):
                b = R.bone(f"w{n}", "facing", (0, 0, 0)); sz = r.uniform(9, 16); blob(R, b, (0, 0, 0), (sz, sz * 0.8, sz), ("soil", "rockD", "rock", "turf")[(j + w) % 4], rot=tuple(r.uniform(-40, 40, 3))); t0 = T * w + 0.05 * j; ks = [(0, (0, -40, -40), "l"), (max(0.001, t0), (s * 6, -14, -46 + 4 * j), "l")]
                for u in (0.25, 0.5, 0.75, 1.0): ks.append((t0 + 0.42 * u, (s * (8 + 46 * u ** 1.2 + 5 * j), 34 * math.sin(math.pi * u ** 0.8) - 14 * u, -46 + 4 * j + 62 * u), "l"))
                c.key(f"w{n}.p", *ks, (L, (s * 60, -44, 20))); c.key(f"w{n}", (0, (0, 0, 0)), (t0, (0, 0, 0)), (t0 + 0.42, (-260, 120 * s, 0), "l"), (L, (-260, 120 * s, 0))); n += 1
    for s in (-1, 1): b = R.bone(f"tusk{(s + 1) // 2}", "facing", (0, 0, 0)); R.curve(b, (11 * s, 3, -30), tuple(K.TT._aim(A(0.9 * s, 0.05, -0.8))), 7, 9, 8, 1.4, (-6, 0, 22 * s), "scar"); c.key(b + ".p", (0, (0, -40, 20)), (0.12, (0, 0, 0), "o"), (1.0, (0, 0, 0)), (1.25, (0, 0, -30), "o"), (L, (0, -50, -30), "i"))
    return R, c
def gore():
    """Out of the ground in pairs, each pair larger, and closing over where you were: six, seventeen blocks."""
    L = 2.3; R, c, r = start("gore", L, 29, 1024); n = 0
    for i in range(6):
        z = -(30 + 44 * i); t = 0.10 * i; k = 0.75 + 0.12 * i
        for s in (-1, 1): x = 25 * k * s; b = R.bone(f"g{n}", "facing", (x, 0, z)); R.curve(b, (x, -12, z), tuple(K.TT._aim(A(0.62 * s, 1, -0.1))), 8, 13 * k, 14 * k, 2.0, (0, 0, -11 * s), "tusk"); [R.cube(b, (x - 9 * k, 3 + 9 * q, z - 9 * k), (18 * k, 3, 18 * k), "gold" if q else "scar") for q in (0, 1)]; H = 105 * k; c.key(b + ".p", (0, (0, -H, 0)), (t, (0, -H, 0)), (t + 0.11, (0, 5, 0), "o"), (t + 0.2, (0, 0, 0)), (1.55 + 0.04 * i, (0, 0, 0)), (min(L, 2.0 + 0.05 * i), (0, -H, 0), "i"), (L, (0, -H, 0))); c.key(b, (0, (0, 0, -16 * s)), (t + 0.05, (0, 0, -16 * s)), (t + 0.22, (0, 0, 5 * s), "o"), (t + 0.34, (0, 0, 0)), (L, (0, 0, 0))); slab(R, c, r, n, x * 1.5, z, -90 * s, 20 * k, 15 * k, 8, t, 40, MAT["fury"], L, 1.5); n += 1
    [clod(R, c, r, i, (r.uniform(-14, 14), 2, -r.uniform(20, 250)), (r.uniform(-70, 70), r.uniform(110, 210), r.uniform(-60, 0)), 0.1 + 0.0022 * i * 10, r.uniform(5, 10), MAT["fury"], L) for i in range(16)]; return R, c
def quake():
    """What comes down is heavier than the ground can say: it splits along eight lines, they are alight, and the edges stand up nine blocks out."""
    L = 2.3; R, c, r = start("quake", L, 30, 1024); n = 0; m = MAT["fury"]
    for i in range(8):
        a = 2 * math.pi * (i + 0.5 + r.uniform(-0.12, 0.12)) / 8; y_ = R.bone(f"ray{i}", "facing", (0, 0, 0), (0, -math.degrees(a), 0))
        for j in range(4): z = -(34 + 30 * j); w = 11 - 2.0 * j; t = 0.03 + 0.045 * j; x = r.uniform(-5, 5); b = R.bone(f"c{i}_{j}", y_, (x, 0, z)); R.cube(b, (x - w / 2, -3, z - 17), (w, 4.4, 34), "scar", rot=(0, r.uniform(-16, 16), 0), pivot=(x, 0, z)); c.key(f"c{i}_{j}.p", (0, (0, -9, 0)), (t, (0, -9, 0)), (t + 0.08, (0, 1.2, 0), "o"), (1.5, (0, 0, 0)), (2.1, (0, -9, 0), "i"), (L, (0, -9, 0)))
        a2 = a + math.pi / 8
        for j, (rad, w, h) in enumerate(((52, 26, 22), (92, 34, 30), (132, 30, 24))): u = a2 + r.uniform(-0.10, 0.10); slab(R, c, r, n, rad * math.sin(u), -rad * math.cos(u), math.degrees(-u) + r.uniform(-14, 14), w, h, 9, 0.05 + 0.05 * j, (30, 44, 56)[j], m, L, 1.55 + 0.04 * j, 0.4); n += 1
        q = R.bone(f"h{i}", "facing", (0, 0, 0)); x, z = 112 * math.sin(a), -112 * math.cos(a); BB.spire(R, q, (x, -4, z), (0.5 * math.sin(a), 1, -0.5 * math.cos(a)), r.uniform(46, 64), 13, ("rockD", "horn")[i % 2], 4, twin=False); sprung(c, f"h{i}", -76, 0.16, L, 1.6, 4, 0.4)
    [clod(R, c, r, i, (60 * math.sin(i), 3, 60 * math.cos(i)), (r.uniform(-110, 110), r.uniform(130, 240), r.uniform(-110, 110)), 0.03, r.uniform(5, 11), m, L) for i in range(20)]; return R, c
def fan():
    L = 2.0; R, c, r = start("fan", L, 31, 256)
    for i in range(5):
        a = -34 + 17 * i; y_ = R.bone(f"y{i}", "facing", (0, 0, 0), (0, a, 0)); b = R.bone(f"k{i}", y_, (0, 26, -20)); FL.knife(R, b, 0, 26, -20, 15.0); D = r.uniform(150, 176); t = 0.35 * D / 176; c.key(b + ".p", (0, (0, 0, 0)), (t, (0, -20, -D), "l"), (1.5, (0, -20, -D)), (L, (0, -46, -D - 8), "i")); c.key(b, (0, (0, 0, 0)), (t, (-26, 0, 0), "l"), (t + 0.06, (-44, 0, 5)), (t + 0.14, (-34, 0, -3)), (t + 0.24, (-38, 0, 0)), (L, (-38, 0, 0)))
    [clod(R, c, r, i, (r.uniform(-80, 80), 1, -r.uniform(120, 170)), (r.uniform(-30, 30), r.uniform(60, 110), -30), 0.33, r.uniform(2, 4), MAT["road"], L) for i in range(7)]; return R, c
def sack():
    L = 12.0; R, c, r = start("sack", L, 32, 512); b = R.bone("bag", "facing", (0, 0, 0)); FL.sack(R, b, (0, 0, 0), 1.18, False); c.key("bag.p", (0, (0, 0, 0)), (L, (0, 0, 0))); return R, c
def onebone(R, b, y=5): BB.round_(R, b, (0, y, 0), 2.6, 26, "bnL", "x"); [blob(R, b, (14 * s, y + 2.6 * q, 0), (6.4, 5.4, 6.4), "bn") for s in (-1, 1) for q in (-1, 1)]
def bone():
    L = 12.0; R, c, r = start("bone", L, 33, 256); b = R.bone("b", "facing", (0, 0, 0), (0, 24, 0)); onebone(R, b, 6); c.key("b.p", (0, (0, 60, 0)), (0.28, (0, 0, 0), "i"), (0.40, (0, 9, 0), "o"), (0.52, (0, 0, 0), "i"), (L, (0, 0, 0))); c.key("b", (0, (0, 0, 60)), (0.28, (0, 0, 8)), (0.40, (0, 20, -12)), (0.52, (0, 30, 0)), (L, (0, 30, 0))); return R, c
def chunkbone(): R, c, r = start("chunkbone", 1.0, 5, 256); b = R.bone("fly", "facing", (0, 0, 0)); t = R.bone("turn", b, (0, 6, 0)); onebone(R, t, 6); c.key("turn", (0, (0, 0, 0)), (1.0, (0, 1100, 0), "l")); return R, c
def pup():
    """A bound, and a bound, and a bound; and gone to earth."""
    L = 1.25; R, c, r = start("pup", L, 34, 256); m = R.bone("run", "facing", (0, 0, 0)); b = R.bone("dog", m, (0, 13, 0)); [blob(R, b, (0, 14, z), (3.6, 3.4, 2.6), "bn") for z in (-6, -2.5, 1, 4.5, 8)]; [R.curve(b, (0.8 * s, 14, z), FL.aim(s, 0.1, 0.1), 4, 2.6, 1.1, 0.8, (0, 0, 32 * s), "bnL") for s in (-1, 1) for z in (-5, -2, 1)]
    h = R.bone("hd", b, (0, 15, -8)); j = R.bone("jw", h, (0, 14, -9)); HD.skull(R, h, j, (0, 15, -8), 0.66, "lampl"); R.tail([f"t{i}" for i in range(4)], b, (0, 14, 9), (0, 0.5, 1), (3, 3, 2.6, 2.4), (1.8, 0.8), (1.8, 0.8), "bnD")
    for f, z in (("f", -5.5), ("h", 6)):
        for s in (-1, 1): q = R.bone(f"{f}{s + 1}", b, (2.4 * s, 13, z)); BB.round_(R, q, (2.4 * s, 9.6, z), 0.9, 7, "bn"); w = R.bone(f"{f}{s + 1}b", q, (2.4 * s, 6, z)); BB.round_(R, w, (2.4 * s, 3.4, z), 0.8, 5.6, "bnD"); R.cube(w, (2.4 * s - 1.1, 0, z - 2.6), (2.2, 1.4, 3.4), "bn"); c.wave(f"{f}{s + 1}", ((52, 0, 0) if f == "f" else (-52, 0, 0)), 5, 0.02 * s); c.wave(f"{f}{s + 1}b", (30, 0, 0) if f == "h" else (-30, 0, 0), 5, 0.12)
    c.key("run.p", (0, (0, 0, 0)), (1.0, (0, 0, -208), "l"), (L, (0, -34, -250), "l")); u = c.T / L * 5; c.C["dog.p"] = np.stack([0 * u, 7 * np.abs(np.sin(math.pi * u)), 0 * u], 1); c.wave("dog", (13, 0, 0), 5, 0.1); c.key("dog", (0, (0, 0, 0)), (0.95, (0, 0, 0)), (1.1, (34, 0, 0)), (L, (40, 0, 0))); c.key("jw", (0, (0, 0, 0)), *[(0.125 + 0.25 * i, ((34, 0, 0) if i % 2 == 0 else (6, 0, 0))) for i in range(5)]); c.wave("hd", (-8, 0, 6), 5, 0.1)
    [clod(R, c, r, i, (r.uniform(-5, 5), 1, -10 - 34 * i), (r.uniform(-30, 30), r.uniform(50, 80), 20), 0.05 + 0.16 * i, r.uniform(2, 4), MAT["road"], L) for i in range(6)]; [slab(R, c, r, i, 9 * s, -214, -90 * s, 9, 7, 4, 0.98, 40, MAT["road"], L, 1.12) for i, s in enumerate((-1, 1))]; return R, c
def bite():
    """Two bows of teeth, outer and inner, the way it looks in a shoulder of mutton. They lean out, and stay; they do not shut."""
    L = 1.6; R, c, r = start("bite", L, 35, 256); n = 0
    for s in (-1, 1):
        for i in range(6): u = (i - 2.5) / 2.5; x, z = 25 * u, -52 + s * 15 * (1.25 - u * u); h = 13 + 6 * (abs(u) < 0.5) + 5 * (i in (1, 4)); b = R.bone(f"t{n}", "facing", (x, 0, z)); R.curve(b, (x, -5, z), FL.aim(0.3 * u, 1, 0.42 * s), 3, h / 2.4, 5.4, 1.2, (7 * s, 0, 0), ("tusk", "bnL")[i % 2]); H = h + 14; t = 0.012 * abs(i - 2.5); c.key(b + ".p", (0, (0, -H, 0)), (t, (0, -H, 0)), (t + 0.07, (0, 3, 0), "o"), (t + 0.14, (0, 0, 0)), (1.0 + 0.03 * i, (0, 0, 0)), (1.42 + 0.03 * i, (0, -H, 0), "i"), (L, (0, -H, 0))); n += 1
    [slab(R, c, r, i, 30 * math.sin(a), -52 - 26 * math.cos(a), -math.degrees(a) + 180, 13, 7, 5, 0.02, 46, MAT["marrow"], L, 1.0) for i, a in enumerate(np.arange(6) * math.pi / 3 + 0.4)]; [clod(R, c, r, i, (r.uniform(-18, 18), 2, -52 + r.uniform(-14, 14)), (r.uniform(-70, 70), r.uniform(70, 130), r.uniform(-60, 30)), 0.02, r.uniform(2, 4.6), MAT["marrow"], L) for i in range(10)]; return R, c
def shot():
    L = 1.1; R, c, r = start("shot", L, 36, 256); y = 40
    for i, (a, k) in enumerate(((0, 1.0), (55, 0.8), (-55, 0.8))): b = R.bone(f"f{i}", "facing", (0, y, -20), (0, 0, a)); R.cube(b, (-7 * k, y - 0.1, -20 - 34 * k), (14 * k, 0.2, 34 * k), "hot", art=tongue(3 + i)); c.key(b + ".p", (0, (0, 0, 0)), (0.10, (0, 0, -8), "o"), (0.101, (0, -400, 0), "l"), (L, (0, -400, 0)))
    q = R.bone("ball", "facing", (0, y, -24)); blob(R, q, (0, y, -24), (5, 5, 5), "ironD"); R.cube(q, (-1, y - 1, -22), (2, 2, 18), "hot"); R.cube(q, (-0.6, y - 0.6, -4), (1.2, 1.2, 16), "ember"); c.key("ball.p", (0, (0, 0, 0)), (0.2, (0, -19, -256), "l"), (0.201, (0, -400, -256), "l"), (L, (0, -400, -256)))
    for i in range(16):                                                                            # (wadding and burnt powder: it is blown out, hangs, and comes down in crumbs)
        v = A(r.uniform(-60, 60), r.uniform(-10, 70), -r.uniform(60, 230)); b = R.bone(f"w{i}", "facing", (0, y, -26)); w = r.uniform(3, 8); blob(R, b, (0, y, -26), (w, w * 0.8, w), ("rockD", "burnt", "ember", "rock")[i % 4]); ks = [(t, tuple(v * (1 - math.exp(-6 * t)) / 6 * 1.6 + A(0, -150 * t * t * 0.5 * (1 + i % 3), 0)), "l") for t in np.linspace(0, L, 9)]; c.key(b + ".p", *ks); c.key(b, (0, (0, 0, 0)), (L, tuple(r.uniform(-300, 300, 3)), "l"))
    return R, c
def volley():
    L = 2.6; R, c, r = start("volley", L, 37, 1024); n = 0; T = 0.9
    for i in (-4, -3, -2, -1, 1, 2, 3, 4):
        x = 48 * i; b = R.bone(f"b{i + 4}", "facing", (x, 0, 0)); round_(R, b, (x, 0, 0), 6.5, 13, "ironD", "y", 3); blob(R, b, (x, 0, 0), (11, 15, 11), "ironD"); R.cube(b, (x - 1.4, 7, -1.4), (2.8, 30, 2.8), "ember"); R.cube(b, (x - 0.8, 32, -0.8), (1.6, 30, 1.6), "rockD"); d = 0.012 * abs(i); c.key(b + ".p", (0, (0, 400, 190)), (T + d, (0, 6, 0), "l"), (T + d + 0.05, (0, -90, 0), "l"), (L, (0, -90, 0))); c.key(b, (0, (25, 0, 0)), (L, (25, 0, 0)))
        for a in (20, 140, 260): u = math.radians(a + 31 * i); slab(R, c, r, n, x + 15 * math.sin(u), -15 * math.cos(u), -a - 31 * i + 180, r.uniform(12, 17), r.uniform(13, 22), 5, T + d, r.uniform(28, 50), MAT["deck"], L, T + 1.0, 0.45); n += 1
        [clod(R, c, r, (i + 4) * 3 + k, (x, 3, 0), (r.uniform(-70, 70), r.uniform(110, 190), r.uniform(-70, 70)), T + d, r.uniform(4, 8), MAT["deck"], L) for k in range(3)]
    return R, c
def wingbone():
    """Grit where it will fall; at 0.8 s a bone of a wing, taller than two men, driven a yard into the ground; it stands."""
    L = 14.0; H = 0.8; R, c, r = start("wingbone", L, 41, 512); b = R.bone("b", "facing", (0, 0, 0), (0, 0, 7)); R.curve(b, (0, -14, 0), OA.aim(0.06, 1, 0), 9, 9.5, 7.5, 3.0, (0, 0, -1.6), "wing", 5.0, 2.4); R.curve(b, (3.0, -12, 0), OA.aim(0.08, 1, 0), 8, 9.4, 2.4, 0.8, (0, 0, -1.6), "marL", 2.4, 1.2); blob(R, b, (-1, 57, 0), (12, 11, 10), "wingD"); blob(R, b, (3, 63, 2), (7, 7, 7), "wing"); [R.cube(b, (-3.4 + 0.5 * q, 8 + 7.4 * q, -3.0), (1.0, 7.4, 6.0), "lumen", rot=(0, 0, 28 * (-1) ** q), pivot=(-3, 12 + 7.4 * q, 0)) for q in range(6)]
    for i in range(22): a = r.uniform(0, 6.28); q = 38 * math.sqrt(r.uniform(0.15, 1)); x, z = q * math.sin(a), q * math.cos(a); t = 0.022 * i; g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(2.0, 4.2); R.cube(g, (x - w / 2, 0, z - w / 2), (w, w, w), ("marL", "lumen", "marD")[i % 3], rot=(0, r.uniform(0, 90), 0), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, 150, 0), "l"), (t, (0, 150, 0), "l"), (t + 0.30, (0, 0, 0), "i"), (2.0, (0, 0, 0)), (2.5, (0, -8, 0)), (L, (0, -8, 0)))
    c.key("b.p", (0, (0, 340, 0), "l"), (H - 0.22, (0, 300, 0), "l"), (H, (0, -5, 0), "i"), (H + 0.1, (0, 0, 0)), (L - 0.4, (0, 0, 0)), (L, (0, -120, 0), "i")); c.key("b", (0, (0, 0, 0)), (H, (0, 0, 0)), (H + 0.05, (0, 0, 5), "l"), (H + 0.12, (0, 0, -4), "l"), (H + 0.2, (0, 0, 2), "l"), (H + 0.3, (0, 0, 0)), (L, (0, 0, 0)))
    for i in range(7): a = i * 0.9; slab(R, c, r, i, 17 * math.sin(a), -17 * math.cos(a), -math.degrees(a) + 180, r.uniform(9, 13), r.uniform(8, 14), 5, H, r.uniform(26, 46), MAT["vow"], 3.0, 2.3)
    [clod(R, c, r, i, (10 * math.sin(i), 1, 10 * math.cos(i)), (r.uniform(-70, 70), r.uniform(80, 150), r.uniform(-70, 70)), H, r.uniform(2.6, 5), MAT["vow"], 3.0) for i in range(9)]; return R, c
def judge():
    """The bone goes, from inside: light stands up out of the ground in blades, the pieces of the bone among it. Two and a half blocks."""
    L = 1.6; R, c, r = start("judge", L, 42, 512); n = 0
    for rad, k, h0, t in ((0, 1, 96, 0.0), (15, 6, 66, 0.01), (30, 9, 40, 0.04)):
        for i in range(k):
            a = 2 * math.pi * (i + r.uniform(-0.2, 0.2)) / k; h = h0 * r.uniform(0.8, 1.15); x, z = rad * math.sin(a), rad * math.cos(a); y_ = R.bone(f"yy{n}", "facing", (x, 0, z), (0, math.degrees(a), 0)); b = R.bone(f"l{n}", y_, (x, 0, z)); w = 11 - 0.11 * rad; tl = OA.aim(0, 1, 0.012 * rad); R.curve(b, (x, -6, z), tl, 4, h / 3.1, w, w * 0.12, (0, 0, 0), "lumen" if n % 3 else "marL"); H = h + 20
            c.key(f"l{n}.p", (0, (0, -H, 0)), (t, (0, -H, 0)), (t + 0.08, (0, 6, 0), "o"), (t + 0.18, (0, 0, 0)), (0.75 + r.uniform(0, 0.15), (0, 0, 0)), (1.3 + r.uniform(0, 0.2), (0, -H, 0), "i"), (L, (0, -H, 0))); n += 1
    for i in range(16): a = r.uniform(0, 6.28); v = r.uniform(50, 130); clod(R, c, r, i, (6 * math.sin(a), r.uniform(4, 50), 6 * math.cos(a)), (v * math.sin(a), r.uniform(70, 170), v * math.cos(a)), 0.01, r.uniform(4, 9), dict(bit=("wing", "wingD", "lumen")), L)
    for i in range(9): a = 2 * math.pi * i / 9; slab(R, c, r, i, 38 * math.sin(a), -38 * math.cos(a), -math.degrees(a) + 180, r.uniform(12, 16), r.uniform(7, 12), 5, 0.02, 46, MAT["vow"], L, 0.95)
    return R, c
def piece(R, b, r, x, z, k, up=0):
    """A bit of somewhere, hanging the wrong way up: what stood on it comes down first. k: how big."""
    q = lambda dx, y, dz, w, h, d, kind: R.cube(b, (x + (dx - w / 2) * k, up + y * k, z + (dz - d / 2) * k), (w * k, h * k, d * k), kind); q(0, 17, 0, 15, 3, 13, "turf"); q(0.5, 20, 0, 12, 4, 10, "soil"); q(-0.5, 24, 0, 8, 5, 7, "rock"); q(0, 29, 0, 4, 4, 4, "rockD"); t = int(r.integers(0, 3))
    if t == 0: q(0, 4, 0, 6.4, 13, 6.4, "wall"); q(0, 2, 0, 8.4, 2.4, 8.4, "tombD"); q(0, -3, 0, 5, 5, 5, "roof"); q(0, -6, 0, 2.4, 3.4, 2.4, "roof")
    if t == 1: q(0, 11, 0, 11, 6, 10, "rock"); q(0, 5, 0, 7.6, 6.4, 7, "rockD"); q(0, -1, 0, 4.6, 6.4, 4.4, "peak"); q(0, -5, 0, 2, 4.4, 2, "peak")
    if t == 2: q(0, 13, 0, 2, 5, 2, "bark"); [q(0, 9 - 4.4 * j, 0, 9 - 2.2 * j, 5, 9 - 2.2 * j, ("pine", "pineL")[j % 2]) for j in range(4)]
def shard():
    """Its shade in dust where it will come down; at 0.8 s a piece of the country, roofs first, and it goes to bits."""
    L = 2.2; H = 0.8; R, c, r = start("shard", L, 51, 512); b = R.bone("b", "facing", (0, 0, 0), (6, 0, 9)); piece(R, b, r, 0, 0, 1.7); c.key("b.p", (0, (0, 330, 0), "l"), (0.12, (0, 300, 0), "l"), (H, (0, 2, 0), "i"), (H + 0.05, (0, -14, 0), "o"), (H + 0.3, (0, -70, 0), "i"), (L, (0, -110, 0))); c.key("b", (0, (0, 50, 0), "l"), (H, (0, 0, 0), "l"), (L, (0, 0, 0)))
    for i in range(20): a = r.uniform(0, 6.28); q = 32 * math.sqrt(r.uniform(0.2, 1)); x, z = q * math.sin(a), q * math.cos(a); t = 0.02 * i; g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(2.0, 4.2); R.cube(g, (x - w / 2, 0, z - w / 2), (w, w, w), ("soil", "turf", "wall")[i % 3], rot=(0, r.uniform(0, 90), 0), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, 150, 0), "l"), (t, (0, 150, 0), "l"), (t + 0.30, (0, 0, 0), "i"), (1.7, (0, 0, 0)), (L, (0, -8, 0)))
    for i in range(8): a = i * 0.785; slab(R, c, r, i, 15 * math.sin(a), -15 * math.cos(a), -math.degrees(a) + 180, r.uniform(11, 15), r.uniform(9, 16), 6, H, r.uniform(26, 48), MAT["chaos"], L, 1.5)
    [clod(R, c, r, i, (10 * math.sin(i), 6, 10 * math.cos(i)), (r.uniform(-110, 110), r.uniform(90, 190), r.uniform(-110, 110)), H, r.uniform(4, 9), MAT["chaos"], L) for i in range(16)]; return R, c
def pour():
    """Everywhere at once, but not within three blocks of him: thirty of them, down at 0.8 s."""
    L = 2.0; H = 0.8; R, c, r = start("pour", L, 52, 1024)
    for i in range(24):
        ring = i % 3; n = 8; a = 2 * math.pi * (i // 3 + 0.33 * ring + r.uniform(-0.12, 0.12)) / n; q = (74, 112, 152)[ring] + r.uniform(-6, 6); x, z = q * math.sin(a), q * math.cos(a); b = R.bone(f"b{i}", "facing", (x, 0, z), (0, r.uniform(0, 360), 0)); piece(R, b, r, x, z, r.uniform(0.9, 1.25)); d = r.uniform(-0.04, 0.04); c.key(f"b{i}.p", (0, (0, 340, 0), "l"), (0.1, (0, 300, 0), "l"), (H + d, (0, 3, 0), "i"), (H + d + 0.06, (0, -10, 0), "o"), (H + 0.5, (0, -46, 0), "i"), (L, (0, -70, 0)))
        [clod(R, c, r, 2 * i + j, (x, 4, z), (r.uniform(-80, 80), r.uniform(80, 170), r.uniform(-80, 80)), H, r.uniform(4, 8), MAT["chaos"], L) for j in range(2)]
    return R, c
def visage():
    """A face, broken off him: three great pieces and the small ones, falling from where it was looking."""
    L = 1.6; R, c, r = start("visage", L, 53, 512); y = 62
    for i in range(26):
        a = r.uniform(0, 6.28); q = 11 * math.sqrt(r.uniform(0, 1)); x, h = q * math.sin(a), q * math.cos(a) * 1.15; w, u = ((9, 11), (10, 8), (8, 9))[i] if i < 3 else (r.uniform(2, 5), r.uniform(2, 5)); k = ("mJoy", "mSad", "mIre", "ochre", "void")[i % 5]; b = R.bone(f"b{i}", "facing", (x, y + h, -16)); R.cube(b, (x - w / 2, y + h - u / 2, -17.6), (w, u, 3.2), k); vx, vy, vz = x * 5 + r.uniform(-20, 20), r.uniform(30, 90) + h * 3, r.uniform(30, 110); G = 260; T = np.linspace(0, L, 9); yy = lambda t: max(vy * t - G * t * t / 2, -(y + h) - 4 - max(0, t - 1.1) * 30); c.key(f"b{i}.p", *[(float(t), (vx * min(t, 1.05), yy(float(t)), -vz * min(t, 1.05)), "l") for t in T]); s = r.uniform(-500, 500, 3); c.key(f"b{i}", (0, (0, 0, 0), "l"), (1.05, tuple(s), "l"), (L, tuple(s)))
    return R, c
def scenery():
    """The world he broke, standing up about you in pieces twelve blocks off. It hangs there, turning a little, for as long as he speaks; then it lets go."""
    L = 11.0; R, c, r = start("scenery", L, 54, 1024)
    for i in range(9):
        a = 2 * math.pi * (i + r.uniform(-0.18, 0.18)) / 9; q = 205 + r.uniform(-12, 26); x, z = q * math.sin(a), q * math.cos(a); b = R.bone(f"b{i}", "facing", (x, 0, z)); k = r.uniform(2.6, 3.8); g = lambda dx, y, dz, w, h, d, kind: R.cube(b, (x + (dx - w / 2) * k, y * k, z + (dz - d / 2) * k), (w * k, h * k, d * k), kind)
        g(0, 0, 0, 16, 4, 13, "turf"); g(0.6, -4, 0, 13, 4.2, 10, "soil"); g(-0.6, -9, 0, 9, 5.2, 7, "rock"); g(0, -14, 0, 4.4, 5.2, 4.4, "rockD")
        if i % 3 == 0: g(0, 4, 0, 7, 17, 7, "wall"); g(0, 20.6, 0, 9, 2, 9, "tombD"); g(0, 22.4, 0, 6, 4, 6, "roof"); g(0, 26.4, 0, 3.2, 4, 3.2, "roof"); g(-5.6, 4, 1, 4, 7, 9, "wall"); g(0, 12, -3.6, 2, 4, 0.8, "void")
        elif i % 3 == 1: g(0, 4, 0, 13, 7, 10, "rock"); g(1, 11, 0, 9, 7, 7.4, "rockD"); g(0.2, 18, 0.4, 5.6, 6, 5, "peak"); g(0, 24, 0.4, 2.6, 5, 2.6, "peak")
        else: [(g(u, 4, w, 1.7, 5, 1.7, "bark"), [g(u, 7.6 + h * j / 3, w, 7 - 2 * j, h / 3 + 0.6, 7 - 2 * j, ("pine", "pineL")[(i + j) % 2]) for j in range(3)]) for u, w, h in ((-4.4, -2, 11), (3.8, -3, 14), (0.4, 3.6, 10))]
        t = 0.05 * i; hi = r.uniform(40, 96); T = tuple(r.uniform(-14, 14, 3)); c.key(f"b{i}.p", (0, (0, -150, 0)), (t, (0, -150, 0)), (t + 0.7, (0, hi, 0), "o"), *[(1.5 + 1.0 * j, (0, hi + 7 * math.sin(j * 1.3 + i), 0), "io") for j in range(9)], (L - 0.8 - t * 0.6, (0, hi, 0)), (L, (0, -170, 0), "i")); c.key(f"b{i}", (0, (0, 0, 0)), (t + 0.7, T, "o"), (6, tuple(-0.6 * v for v in T), "io"), (L - 0.9, T, "io"), (L, tuple(3 * v for v in T), "i"))
    [clod(R, c, r, i, (205 * math.sin(i * 0.4), 4, 205 * math.cos(i * 0.4)), (0, r.uniform(120, 220), 0), 0.05 + 0.02 * i, r.uniform(8, 15), MAT["chaos"], L) for i in range(16)]; return R, c
def jet():
    """A spear of water thirteen blocks long, at the height of a man's chest. It is out in a fifth of a second and falls down where it is."""
    L = 1.3; R, c, r = start("jet", L, 61, 1024); n = 9
    for i in range(n):
        z = -18 - 22 * i; w = 13 - 0.8 * i; g = R.bone(f"g{i}", "facing", (0, 24, z)); R.cube(g, (-w / 2, 24 - w / 2, z - 23), (w, w, 23), ("wat", "watD")[i % 2], rot=(0, 0, 14 * i), pivot=(0, 24, z)); a = 0.9 * i
        for k in (0, 2.1, 4.2): x, y = (w * 0.62) * math.sin(a + k), 24 + (w * 0.62) * math.cos(a + k); R.cube(g, (x - 1.6, y - 1.6, z - 26), (3.2, 3.2, 25), ("watL", "foam", "wat")[int(k / 2.1)], rot=(0, 0, math.degrees(a + k)), pivot=(x, y, z))
        t = 0.02 * i; c.key(f"g{i}.p", (0, (0, 0, 22.0 * i + 10), "l"), (t, (0, 0, 22.0 * i + 10), "l"), (t + 0.05, (0, 0, 0), "l"), (0.62 + 0.02 * i, (0, 0, 0)), (1.05 + 0.02 * i, (0, -52, -8), "i"), (L, (0, -60, -8))); c.key(f"g{i}", (0, (0, 0, 0), "l"), (0.7, (0, 0, 160), "l"), (L, (0, 0, 220), "l"))
    q = R.bone("tip", "facing", (0, 24, -214)); BB.spire(R, q, (0, 24, -212), (0, 0, -1), 24, 8, "watL", 3, twin=False); [R.curve(q, (3.4 * math.sin(k), 24 + 3.4 * math.cos(k), -208), OA.aim(0.8 * math.sin(k), 0.8 * math.cos(k), -0.3), 2, 4, 3.4, 1.4, (0, 0, 0), "foam") for k in np.arange(6) * math.pi / 3]; c.key("tip.p", (0, (0, 0, 200), "l"), (0.2, (0, 0, 0), "l"), (0.66, (0, 0, 0)), (1.1, (0, -52, -20), "i"), (L, (0, -60, -20)))
    [clod(R, c, r, i, (r.uniform(-6, 6), 24, -r.uniform(30, 210)), (r.uniform(-70, 70), r.uniform(10, 90), -r.uniform(0, 80)), 0.05 + 0.008 * i, r.uniform(3, 7), MAT["mere"], L) for i in range(20)]; return R, c
def geyser():
    """Froth on the ground; at 0.8 s a column of it as high as he is, that breaks at the top and comes down in lumps."""
    L = 2.1; H = 0.8; R, c, r = start("geyser", L, 62, 512)
    for i in range(18): a = r.uniform(0, 6.28); q = 27 * math.sqrt(r.uniform(0.1, 1)); x, z = q * math.sin(a), q * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(4, 8); R.cube(g, (x - w / 2, -w, z - w / 2), (w, w, w), ("foam", "watL", "wat")[i % 3], rot=(0, r.uniform(0, 90), 0), pivot=(x, 0, z)); f = r.uniform(0, 0.2); c.key(f"q{i}.p", (0, (0, -2, 0)), *[(0.1 + f + 0.16 * j, (0, w * (0.75 if j % 2 else 0.2), 0), "io") for j in range(4)], (H, (0, w, 0)), (1.5, (0, 0.6 * w, 0)), (L, (0, -2, 0)))
    for i in range(7):
        a = 0.9 * i; x, z = (0, 0) if i == 0 else (9 * math.sin(a), 9 * math.cos(a)); h = 88 if i == 0 else r.uniform(44, 74); w = 15 if i == 0 else 10; g = R.bone(f"g{i}", "facing", (x, 0, z)); R.curve(g, (x, -4, z), OA.aim(0.10 * math.sin(a), 1, 0.10 * math.cos(a)), 5, h / 4.4, w, w * 0.62, (0, 0, 2 * (-1) ** i), ("wat", "watD", "watL")[i % 3]); top = A(x * 1.9, h, z * 1.9)
        for j in range(4): u = 1.6 * j + i; R.cube(g, tuple(top + A(5 * math.sin(u) - 3.6, 2.2 * j - 6, 5 * math.cos(u) - 3.6)), (7.2, 5.4, 7.2), "foam", rot=(0, 30 * j, 12 * (-1) ** j), pivot=tuple(top))
        D = h + 22; c.key(f"g{i}.p", (0, (0, -D, 0)), (H - 0.04, (0, -D, 0)), (H + 0.10 + 0.015 * i, (0, 5, 0), "o"), (H + 0.42, (0, 0, 0)), (H + 0.95, (0, -D, 0), "i"), (L, (0, -D, 0)))
    [clod(R, c, r, i, (6 * math.sin(i), 10, 6 * math.cos(i)), (r.uniform(-80, 80), r.uniform(130, 215), r.uniform(-80, 80)), H + 0.02, r.uniform(4, 8), MAT["mere"], L) for i in range(16)]; return R, c
def wave():
    """A wall of the lake, twenty-six blocks across, with one place to go through it (at the middle of it, x = 0). It gets up in 0.9 s and goes twenty-four blocks ahead in 1.3."""
    L = 2.9; T0, T1 = 0.9, 2.2; R, c, r = start("wave", L, 63, 1024); w = R.bone("w", "facing", (0, 0, 0)); c.key("w.p", (0, (0, 0, 0)), (T0, (0, 0, 0)), (T1, (0, 0, -384), "l"), (L, (0, 0, -420), "o"))
    for i in range(-10, 11):
        if abs(i) < 2: continue                                                                    # (the gap: 3.6 blocks)
        x = i * 20.5 - 8 * (1 if i > 0 else -1); e = 1 - 0.034 * abs(i); h = e * (60 + 7 * math.sin(i * 1.7)); g = R.bone(f"g{i + 10}", w, (x, 0, 0)); Q = lambda y, z, H_, D, k, rx=0, W=20.5, dx=0: R.cube(g, (x + dx - W / 2, y, z - D / 2), (W, H_, D), k, rot=(rx, 0, 0), pivot=(x, y, z)); Q(-3, 9, h * 0.30, 30, "watD"); Q(h * 0.22, 7, h * 0.30, 20, "wat", 8); Q(h * 0.46, 3, h * 0.28, 14, "wat", 20); Q(h * 0.68, -3, h * 0.22, 12, "watL", 46); Q(h * 0.84, -12, 6, 15, "foam", 6)
        for j in range(3): u = r.uniform(-7, 7); Q(h * 0.84 - 5 - 3 * j, -18 - 2.0 * (j % 2), 6, 6, "foam", 20 * j, r.uniform(5, 8), u)
        [Q(h * (0.2 + 0.2 * j), -4 + 4 * j if False else -3.2 + 1.2 * j, 1.6, 4, "watL", 14, 17, 0) for j in range(2)]; d = 0.02 * abs(i); c.key(f"g{i + 10}.p", (0, (0, -h - 14, 0)), (d, (0, -h - 14, 0)), (T0 - 0.35 + d, (0, 3, 0), "o"), *[(T0 + 0.22 * j, (0, 2.6 * math.sin(j * 1.9 + i), 0), "io") for j in range(0, 6)], (T1, (0, 0, 0)), (T1 + 0.55, (0, -h - 16, 0), "i"), (L, (0, -h - 16, 0)))
    [clod(R, c, r, i, (r.uniform(-200, 200), 20, -20 - 20 * i), (r.uniform(-20, 20), r.uniform(60, 130), -r.uniform(120, 260)), T0 + 0.065 * i, r.uniform(4, 8), MAT["mere"], L) for i in range(18)]; return R, c
def spill():
    """All he had on his head, over the front of it."""
    L = 1.7; R, c, r = start("spill", L, 64, 512)
    for i in range(12): x = r.uniform(-9, 9); w = r.uniform(6, 11); g = R.bone(f"g{i}", "facing", (x, 40, -36)); R.cube(g, (x - w / 2, 34, -36 - w / 2), (w, r.uniform(8, 15), w * 0.8), ("wat", "watL", "watD", "foam")[i % 4], rot=(0, r.uniform(-40, 40), 0), pivot=(x, 40, -36)); t = 0.03 * i; c.key(f"g{i}.p", (0, (0, -60, 0), "l"), (t, (0, -60, 0), "l"), (t + 0.01, (0, 6, 6), "l"), (t + 0.34, (x * 0.6, -44, -8 - i), "i"), (L, (x, -62, -10)))
    [slab(R, c, r, i, 22 * math.sin(i * 0.7), -40 - 22 * math.cos(i * 0.7), -math.degrees(i * 0.7) + 180, 13, 9, 6, 0.3, 40, MAT["mere"], L, 0.85) for i in range(9)]; [clod(R, c, r, i, (r.uniform(-14, 14), 6, -40), (r.uniform(-120, 120), r.uniform(70, 150), r.uniform(-120, 90)), 0.3 + 0.01 * i, r.uniform(4, 8), MAT["mere"], L) for i in range(14)]; return R, c
def ranked(R, i, x, z, k, up, s=1.55, par="facing"): b = R.bone(up, par, (x, 0, z)); PI.soldier(R, b, x, 0, z, s, k); return b
def rank():
    """Five of them, up out of the floor to their feet by 0.4 s. They thrust together at 1.5, 3.5 and 5.5 s. After nine they go back."""
    L = 9.4; R, c, r = start("rank", L, 65, 1024)
    for i in range(5):
        x = (i - 2) * 27.0; ranked(R, i, x, 0, i, f"m{i}"); t = 0.05 * abs(i - 2); c.key(f"m{i}.p", (0, (0, -44, 0)), (t, (0, -44, 0)), (t + 0.3, (0, 2, 0), "o"), (t + 0.36, (0, 0, 0)), *[q for h in (1.5, 3.5, 5.5) for q in ((h - 0.35, (0, 0, 0)), (h - 0.1, (0, -1.5, 9), "o"), (h + 0.02, (0, -1.5, -15), "i"), (h + 0.3, (0, -1.5, -15)), (h + 0.7, (0, 0, 0), "io"))], (8.6 + t, (0, 0, 0)), (9.2 + t, (0, -44, 0), "i"), (L, (0, -44, 0))); c.key(f"m{i}", (0, (0, 0, 0)), *[q for h in (1.5, 3.5, 5.5) for q in ((h - 0.35, (0, 0, 0)), (h - 0.1, (-9, 0, 0), "o"), (h + 0.02, (17, 0, 0), "i"), (h + 0.3, (17, 0, 0)), (h + 0.7, (0, 0, 0), "io"))], (L, (0, 0, 0)))
        [slab(R, c, r, 2 * i + j, x + 9 * (2 * j - 1), -9, 180 + 20 * (2 * j - 1), 11, 7, 5, t + 0.05, 40, MAT["fired"], L, 0.6) for j in (0, 1)]
    return R, c
def rankfall():
    """And that is what is left of them when their own general has been through."""
    L = 2.2; R, c, r = start("rankfall", L, 66, 1024); G = 320
    for i in range(5):
        x = (i - 2) * 27.0
        for j in range(9):
            y = (3, 3, 10, 16, 22, 28, 12, 14, 20)[j] * 1.1 + 2; w = (6, 6, 11, 10, 11, 8, 5, 5, 4)[j]; X = x + (-5, 5, 0, -2, 2, 0, -9, 9, 0)[j]; b = R.bone(f"b{i}_{j}", "facing", (X, y, 0)); R.cube(b, (X - w / 2, y - 4, -w * 0.4), (w, r.uniform(5, 9), w * 0.8), ("clay", "clayL", "clayD", ("pigB", "pigR", "pigG")[i % 3])[j % 4]); vx, vy, vz = r.uniform(-60, 60) + (X - x) * 4, r.uniform(60, 170), -r.uniform(60, 220); T = np.linspace(0, 1.4, 8); st = lambda t: max(3 - y, vy * t - G * t * t / 2); c.key(f"b{i}_{j}.p", *[(float(t), (vx * min(t, 1.0), st(float(t)), vz * min(t, 1.0)), "l") for t in T], (1.7, (vx, 3 - y, vz)), (L, (vx, -y - 8, vz), "i")); a = r.uniform(-400, 400, 3); c.key(f"b{i}_{j}", (0, (0, 0, 0), "l"), (1.0, tuple(a), "l"), (L, tuple(a)))
    return R, c
def march():
    """A rank on the move: seven places and one of them empty (the middle, x = 0). Up at 0.4 s, then twenty-two blocks ahead in two seconds, thrusting on every step, and into the ground."""
    L = 3.2; T0, T1 = 0.6, 2.6; R, c, r = start("march", L, 67, 1024); w = R.bone("w", "facing", (0, 0, 0)); c.key("w.p", (0, (0, 0, 0)), (T0, (0, 0, 0)), (T1, (0, 0, -352), "l"), (L, (0, 0, -370), "o"))
    for i in range(-4, 5):
        if i == 0: continue
        x = i * 27.0 + 6 * (1 if i > 0 else -1); ranked(R, i, x, 0, i + 4, f"s{i + 4}", 1.55, w); t = 0.03 * abs(i); ks = [(0, (0, -44, 0)), (t, (0, -44, 0)), (t + 0.3, (0, 1, 0), "o"), (T0, (0, 0, 0))]; rs = [(0, (0, 0, 0)), (T0, (0, 0, 0))]
        for j in range(8): u = T0 + 0.25 * j; ks += [(u + 0.12, (0, 3, -5)), (u + 0.25, (0, 0, 0))]; rs += [(u + 0.12, (14, 0, 5 * (-1) ** j)), (u + 0.25, (4, 0, 0))]
        c.key(f"s{i + 4}.p", *ks, (T1 + 0.1, (0, 0, 0)), (T1 + 0.5, (0, -44, 0), "i"), (L, (0, -44, 0))); c.key(f"s{i + 4}", *rs, (L, (0, 0, 0)))
    return R, c
def loosed(R, b, y, z, s, bare=False):
    shaft = "grey" if bare else "wood"; round_(R, b, (0, y, z), 1.1 * s, 40 * s, shaft, "z"); BB.spire(R, b, (0, y, z - 19 * s), (0, 0, -1), 13 * s, 5 * s, "rime" if bare else "leafL", 3, twin=False); [R.curve(b, (0, y, z + 6 * s), OA.aim(math.sin(k) * 0.8, math.cos(k) * 0.8, 0.9), 3, 3.6 * s, 2.6 * s, 0.9, (0, 0, 0), ("greyD", "rime", "grey")[j % 3] if bare else ("leaf", "leafL", "leafA")[j % 3]) for j, k in enumerate(np.arange(5) * 1.2566)]; [round_(R, b, (0, y, z - 13 * s + 9 * s * j), 1.7 * s, 1.6 * s, "woodD", "z") for j in range(3)]
def arrow():
    """Twenty-four blocks in a third of a second, and what grew along the way."""
    L = 1.1; R, c, r = start("arrow", L, 68, 512); b = R.bone("a", "facing", (0, 26, -20)); loosed(R, b, 26, -24, 1.0); c.key("a.p", (0, (0, 0, 0), "l"), (0.36, (0, -4, -350), "l"), (0.38, (0, -80, -352), "l"), (L, (0, -80, -352))); c.key("a", (0, (0, 0, 0), "l"), (0.36, (0, 0, 420), "l"), (L, (0, 0, 420)))
    for i in range(18): z = -34 - 18.5 * i; x = 5 * math.sin(i * 1.3); g = R.bone(f"l{i}", "facing", (x, 25, z)); w = r.uniform(2.6, 4.4); R.cube(g, (x - w / 2, 25 - w * 0.3, z - w * 0.7), (w, w * 0.6, w * 1.4), ("leaf", "leafL", "leafA")[i % 3]); t = 0.02 * i; c.key(f"l{i}.p", (0, (0, -60, 0), "l"), (t, (0, -60, 0), "l"), (t + 0.01, (0, 0, 0), "l"), (t + 0.3, (r.uniform(-12, 12), 6, 0), "o"), (L, (r.uniform(-18, 18), -34, 0), "i")); c.key(f"l{i}", (0, (0, 0, 0), "l"), (L, tuple(r.uniform(-420, 420, 3)), "l"))
    return R, c
def bolt():
    """The one she draws to the ear. A tree would be proud of it."""
    L = 1.6; R, c, r = start("bolt", L, 69, 512); b = R.bone("a", "facing", (0, 28, -30)); loosed(R, b, 28, -46, 2.0, True); c.key("a.p", (0, (0, 0, 0), "l"), (0.34, (0, -6, -350), "l"), (0.37, (0, -120, -360), "l"), (L, (0, -120, -360))); c.key("a", (0, (0, 0, 0), "l"), (0.34, (0, 0, 540), "l"), (L, (0, 0, 540)))
    for i in range(13):                                                                                # (roots come up behind it, all leaning the way it went)
        z = -36 - 26 * i
        for s in (-1, 1): g = R.bone(f"r{i}_{s + 1}", "facing", (7 * s, 0, z)); h = r.uniform(18, 34); R.curve(g, (7 * s, -4, z), OA.aim(0.5 * s, 0.9, -0.55), 4, h / 3.4, 5.0, 1.0, (8, 0, -8 * s), ("grey", "greyD", "wood")[(i + s) % 3]); t = 0.03 + 0.026 * i; c.key(f"r{i}_{s + 1}.p", (0, (0, -h - 12, 0)), (t, (0, -h - 12, 0)), (t + 0.09, (0, 3, 0), "o"), (0.95, (0, 0, 0)), (1.5, (0, -h - 12, 0), "i"), (L, (0, -h - 12, 0)))
    [clod(R, c, r, i, (0, 6, -40 - 20 * i), (r.uniform(-90, 90), r.uniform(80, 160), -r.uniform(0, 60)), 0.03 + 0.02 * i, r.uniform(3, 7), MAT["root"], L) for i in range(16)]; return R, c
def roots():
    """The ground works; at 0.6 s a fist's worth of forest is through it, two blocks about, and stays a while."""
    L = 2.6; H = 0.6; R, c, r = start("roots", L, 70, 512)
    for i in range(14): a = 2 * math.pi * i / 14; q = r.uniform(16, 28); x, z = q * math.sin(a), q * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(3, 6); R.cube(g, (x - w / 2, -w, z - w / 2), (w, w, w), ("soil", "moss", "woodD")[i % 3], rot=(0, r.uniform(0, 90), 0), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, 0, 0)), *[(0.06 + 0.13 * j, (0, w * (0.9 if j % 2 else 0.3), 0), "io") for j in range(4)], (H, (0, w, 0)), (2.0, (0, w * 0.8, 0)), (L, (0, -2, 0)))
    for i in range(11):
        a = 2 * math.pi * i / 11; q = 0 if i == 0 else r.uniform(8, 20); x, z = q * math.sin(a), q * math.cos(a); h = 50 if i == 0 else r.uniform(24, 42); g = R.bone(f"r{i}", "facing", (x, 0, z)); d = A(0.45 * math.sin(a), 1, 0.45 * math.cos(a)); R.curve(g, (x, -5, z), OA.aim(*d), 5, h / 4.2, 6.6 if i == 0 else 5, 1.0, (0, 0, 7 * (-1) ** i), ("wood", "woodD", "grey")[i % 3]); d /= np.linalg.norm(d); R.curve(g, tuple(A(x, 0, z) + d * h * 0.4), OA.aim(d[0] + 0.7 * (-1) ** i, 0.7, d[2]), 3, h / 9, 2.6, 0.8, (0, 0, 0), "woodD"); c.key(f"r{i}.p", (0, (0, -h - 14, 0)), (H - 0.03, (0, -h - 14, 0)), (H + 0.08 + 0.01 * i, (0, 4, 0), "o"), (H + 0.2, (0, 0, 0)), (2.0, (0, 0, 0)), (2.5, (0, -h - 14, 0), "i"), (L, (0, -h - 14, 0)))
    [clod(R, c, r, i, (5 * math.sin(i), 6, 5 * math.cos(i)), (r.uniform(-80, 80), r.uniform(80, 150), r.uniform(-80, 80)), H, r.uniform(3, 6), MAT["root"], L) for i in range(12)]; return R, c
def skyfall():
    """One of those she shot at nothing, a second ago. Down at 1.0 s."""
    L = 3.4; H = 1.0; R, c, r = start("skyfall", L, 71, 512); b = R.bone("a", "facing", (0, 0, 0), (-90, 0, 0)); loosed(R, b, 0, -6, 1.7, True); c.key("a.p", (0, (0, 420, 0), "l"), (H - 0.26, (0, 340, 0), "l"), (H, (0, 26, 0), "l"), (2.8, (0, 26, 0)), (L, (0, -80, 0), "i")); c.key("a", (0, (0, 0, 0)), (H, (0, 0, 0)), (H + 0.05, (0, 0, 6), "l"), (H + 0.13, (0, 0, -4), "l"), (H + 0.24, (0, 0, 0)), (L, (0, 0, 0)))
    for i in range(16): a = r.uniform(0, 6.28); q = 30 * math.sqrt(r.uniform(0.2, 1)); x, z = q * math.sin(a), q * math.cos(a); t = 0.03 * i; g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(3, 5); R.cube(g, (x - w / 2, 0, z - w / 2), (w, 1.4, w), ("leafA", "leaf", "leafL")[i % 3], rot=(0, r.uniform(0, 90), 0), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, 130, 0), "l"), (t, (0, 120, 0), "l"), (t + 0.42, (0, 0, 0), "io"), (3.0, (0, 0, 0)), (L, (0, -4, 0)))
    for i in range(8): a = 0.785 * i; x, z = 12 * math.sin(a), 12 * math.cos(a); h = r.uniform(18, 32); g = R.bone(f"r{i}", "facing", (x, 0, z)); R.curve(g, (x, -4, z), OA.aim(0.8 * math.sin(a), 0.9, 0.8 * math.cos(a)), 4, h / 3.4, 5, 1, (0, 0, 8 * (-1) ** i), ("grey", "greyD")[i % 2]); c.key(f"r{i}.p", (0, (0, -h - 12, 0)), (H, (0, -h - 12, 0)), (H + 0.1, (0, 3, 0), "o"), (2.7, (0, 0, 0)), (3.2, (0, -h - 12, 0), "i"), (L, (0, -h - 12, 0)))
    return R, c
def lancehead(R, b, x, z, h, k=0, y0=-6):
    """A drowned man's spear, point up."""
    round_(R, b, (x, y0 + h / 2, z), 1.3, h, ("oakD", "bark", "verdD")[k % 3], "y"); BB.spire(R, b, (x, y0 + h, z), (0, 1, 0), 15, 4.8, ("steel", "verdL")[k % 2], 3, twin=False); round_(R, b, (x, y0 + h, z), 2.0, 2.4, "brass", "y"); k % 2 and R.cube(b, (x - 0.4, y0 + h - 14, z), (0.8, 10, 7), "crimson")
def spears():
    """The points show first. At 0.6 s all of them are up, two blocks about, as high as he is; and there they stay a while."""
    L = 2.6; H = 0.6; R, c, r = start("spears", L, 81, 512)
    for i in range(13):
        a = 2.4 * i; q = 0 if i == 0 else 7 + 1.9 * i; x, z = q * math.sin(a), q * math.cos(a); h = r.uniform(34, 52) * (1.25 if i == 0 else 1); g = R.bone(f"r{i}", "facing", (x, 0, z), (r.uniform(-7, 7) - 0.8 * z, 0, r.uniform(-7, 7) + 0.8 * x)); lancehead(R, g, x, z, h, i); D = h + 24; c.key(f"r{i}.p", (0, (0, -D, 0)), (0.10 + 0.02 * i, (0, -D, 0)), (0.16 + 0.02 * i, (0, 10 - D + 8, 0), "o"), (H - 0.04, (0, 9 - D + 8, 0)), (H + 0.07, (0, 5, 0), "o"), (H + 0.16, (0, 0, 0)), (2.0 + 0.02 * i, (0, 0, 0)), (2.45, (0, -D, 0), "i"), (L, (0, -D, 0)))
    for i in range(9): a = 0.698 * i; q = r.uniform(14, 30); x, z = q * math.sin(a), q * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(5, 9); R.cube(g, (x - w / 2, -4, z - w / 2), (w, 6, w), ("soil", "barn2", "verdD")[i % 3], rot=(r.uniform(-20, 20), r.uniform(0, 90), 0), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, -4, 0)), (H, (0, 0, 0)), (H + 0.06, (0, 4, 0)), (H + 0.16, (0, 0.5, 0), "i"), (2.1, (0, 0, 0)), (L, (0, -7, 0)))
    [clod(R, c, r, i, (6 * math.sin(i), 4, 6 * math.cos(i)), (r.uniform(-90, 90), r.uniform(90, 170), r.uniform(-90, 90)), H, r.uniform(3, 6), MAT["tide"], L) for i in range(12)]; return R, c
def ghost(R, b, x, i, w, s=1.35):
    """One of the drowned horse: the front of a horse, the lance beside it, and behind that only water."""
    V = lambda *v: tuple(A(*v) * s + [x, 0, 0]); bone = R.bone(b, w, (x, 0, 0)); B_ = lambda p, d, k, **q: blob(R, bone, V(*p), tuple(A(*d) * s), k, **q); B_((0, 26, 0), (12, 14, 16), "sea"); B_((0, 24, 14), (10, 10, 14), "seaD"); B_((0, 21, 26), (6, 6, 12), "watD"); B_((0, 35, -10), (8, 14, 9), "sea", rot=(-34, 0, 0)); B_((0, 45, -17), (6.4, 7, 7), "bn"); B_((0, 41, -23), (4.8, 5, 9), "bn", rot=(32, 0, 0)); [R.cube(bone, V(2.9 * q - 0.9, 44.4, -20.6), tuple(A(1.8, 1.8, 2) * s), "will") for q in (-1, 1)]
    for j in range(4): R.curve(bone, V(0, 48 - 4 * j, -11 + 3 * j), OA.aim(0.3 * (-1) ** j, 0.35, 1), 3, 5.0 * s, 4.4 * s, 1.2, (8, 0, 0), ("foam", "watL", "wat")[j % 3])
    for q in (-1, 1): R.curve(bone, V(5 * q, 27, 6), OA.aim(0.5 * q, 0.2, 1), 4, 6.4 * s, 5 * s, 1.4, (-7, 0, 0), ("foam", "wat")[q > 0])
    round_(R, bone, V(8 * (-1) ** i, 33, -8), 1.0 * s, 52 * s, "oakD", "z"); BB.spire(R, bone, V(8 * (-1) ** i, 33, -34), (0, 0, -1), 13 * s, 4 * s, "steel", 3, twin=False); R.cube(bone, V(8 * (-1) ** i - 0.4, 26, -30), tuple(A(0.8, 6, 12) * s), "crimson")
    for q, n in ((-1, "r"), (1, "l")): l = R.bone(f"{b}_{n}", b, V(3.6 * q, 22, -4)); R.cube(l, V(3.6 * q - 1.8, 9, -6), tuple(A(3.6, 14, 4.4) * s), "seaD"); R.cube(l, V(3.6 * q - 1.6, 0, -9), tuple(A(3.2, 10, 3.8) * s), "nagD"); R.cube(l, V(3.6 * q - 2, -1, -10), tuple(A(4, 3, 5.4) * s), "hoof")
def host():
    """전군, 돌격. Six horse abreast with a man's width between the middle two (x = 0): out of the ground at 0.3 s, away at 0.6, twenty-six blocks by 1.9 s, and into it again."""
    L = 2.7; T0, T1 = 0.6, 1.9; R, c, r = start("host", L, 82, 1024); w = R.bone("w", "facing", (0, 0, 0)); c.key("w.p", (0, (0, 0, 0)), (T0, (0, 0, 0)), (T1, (0, 0, -416), "l"), (L, (0, 0, -440), "o")); n = 0
    for q in (-1, 1):
        for i in range(3):
            b = f"g{n}"; ghost(R, b, q * (39 + 32 * i), n, "w"); t = 0.05 * i; ks = [(0, (0, -86, 0)), (t, (0, -86, 0)), (t + 0.3, (0, 4, 0), "o"), (T0, (0, 0, 0))]; rs = [(0, (-30, 0, 0)), (t + 0.3, (-24, 0, 0)), (T0, (4, 0, 0))]; ls = [(0, (-50, 0, 0)), (T0 - 0.1, (-50, 0, 0))]
            for j in range(4): u = T0 + 0.325 * j; ks += [(u + 0.16, (0, 11, -4)), (u + 0.325, (0, 0, 0))]; rs += [(u + 0.10, (-9, 0, 0)), (u + 0.26, (9, 0, 0))]; ls += [(u + 0.10, (-66, 0, 0)), (u + 0.26, (34, 0, 0))]
            c.key(b + ".p", *ks, (T1 + 0.4, (0, -86, 0), "i"), (L, (0, -86, 0))); c.key(b, *rs, (T1 + 0.3, (26, 0, 0)), (L, (26, 0, 0))); [c.key(f"{b}_{e}", *ls, (L, (0, 0, 0)), late=0.05 * k) for k, e in enumerate("rl")]; n += 1
    return R, c
def steed():
    """What he got out of. It lies as it fell; and the ground, which had lent it, has it back (from 2.4 s)."""
    L = 4.0; R, c, r = start("steed", L, 83, 512); b = R.bone("a", "facing", (0, 0, 0)); blob(R, b, (0, 9, 4), (15, 15, 44), "nag", rot=(0, 0, 8)); blob(R, b, (3, 10, -16), (15, 15, 16), "nag"); [R.curve(b, (-3, 16.6, z), OA.aim(1, 0.1, 0), 4, 4.4, 2.2, 1.4, (0, 0, -24), "bn") for z in (-6, -1, 4, 9, 14)]; [blob(R, b, tuple(A(2, 9, -22) + A(-0.35, 0.05, -1) * 6 * q), (10 - q, 11 - q, 10), "nag") for q in range(4)]
    blob(R, b, (-9, 8, -46), (8, 8, 10), "bn"); blob(R, b, (-12, 6, -54), (6, 6, 11), "bnD", rot=(0, -14, 0)); R.cube(b, (-13.2, 8.4, -48), (3, 2.4, 3), "dark"); R.curve(b, (-10, 11, -50), OA.aim(-0.2, 0.7, -1), 4, 4, 2.8, 0.8, (0, 0, 0), "steel"); [R.cube(b, (-8 + 3 * q, 15.6, -22 + 11 * q), (13, 2.0, 11), ("verd", "verdD")[q % 2], rot=(0, 9 * q, 6), pivot=(0, 16, 0)) for q in range(4)]
    for i, (z, d) in enumerate(((-14, -0.5), (-18, 0.1), (22, 0.7), (18, 0.2))): R.curve(b, (-6, 6 + 3 * (i % 2), z), OA.aim(-1, -0.1, d), 5, 6.4, 5.6, 3.0, (0, -12 * (-1) ** (i // 2), 0), "nagD"); 
    for i in range(6): R.curve(b, (3, 14, -40 + 5 * i), OA.aim(0.8, 0.2, 0.4), 3, 6, 3.6, 1.0, (0, 0, -20), ("indigoD", "nagD")[i % 2])
    [R.curve(b, (2 * q, 9, 24), OA.aim(0.3 * q, -0.1, 1), 4, 6, 4, 1.0, (-6, 0, 0), ("nagD", "indigoD")[q % 2]) for q in (-1, 0, 1)]; c.key("a.p", (0, (0, 5, 0)), (0.12, (0, 0, 0), "i"), (0.22, (0, 2, 0), "o"), (0.32, (0, 0, 0), "i"), (2.4, (0, 0, 0)), (3.9, (0, -32, 0), "i"), (L, (0, -32, 0))); c.key("a", (0, (0, 0, 14)), (0.12, (0, 0, 0), "i"), (2.4, (0, 0, 0)), (3.9, (-9, 0, 5)), (L, (-9, 0, 5)))
    for i in range(12): a = 0.524 * i; x, z = 20 * math.sin(a), 40 * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(7, 12); R.cube(g, (x - w / 2, -5, z - w / 2), (w, 7, w), ("soil", "barn2", "verdD")[i % 3], rot=(18 * math.cos(a), r.uniform(0, 50), -18 * math.sin(a)), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, -8, 0)), (0.1, (0, -8, 0)), (0.2, (0, 2, 0), "o"), (3.3, (0, 0, 0)), (3.9, (0, -9, 0)), (L, (0, -9, 0)))
    return R, c
def hoof():
    """Where he has trodden it shines: two halves of a print; and at 0.8 s the light that is in it stands up."""
    L = 2.1; H = 0.8; R, c, r = start("hoof", L, 84, 512)
    for q in (-1, 1):
        g = R.bone(f"h{q + 1}", "facing", (0, 0, 0)); [R.cube(g, (q * (2.4 + 1.1 * math.sin(math.pi * (i + 0.5) / 7) * 5.4) - 2.9, 0.0, -20 + 5.4 * i), (5.8, 1.2, 5.6), ("moon", "moonD", "halo")[(i + q) % 3], rot=(0, q * (24 - 8 * i), 0), pivot=(q * 7, 0, -17 + 5.4 * i)) for i in range(7)]; c.key(f"h{q + 1}.p", (0, (0, -3, 0)), (0.12, (0, 0.6, 0), "o"), (H, (0, 0.8, 0)), (1.6, (0, 0.6, 0)), (L, (0, -3, 0)))
    for i in range(14):
        a = 2.4 * i; q = 3 + 1.5 * i; x, z = q * math.sin(a), q * math.cos(a); h = (62 - 2.2 * i) * r.uniform(0.9, 1.1); o = 0.12 + 0.045 * i; g = R.bone(f"r{i}", "facing", (x, 0, z)); R.curve(g, (x, -5, z), OA.aim(o * math.sin(a), 1, o * math.cos(a)), 6, h / 5.2, 5.4, 0.8, (5 * math.cos(a), 0, 5 * math.sin(a)), ("moon", "halo", "moonD")[i % 3], 1.0, 0.45); D = h + 20; c.key(f"r{i}.p", (0, (0, -D, 0)), (H - 0.03 + 0.008 * i, (0, -D, 0)), (H + 0.09 + 0.01 * i, (0, 6, 0), "o"), (H + 0.2, (0, 0, 0)), (1.35 + 0.02 * i, (0, 0, 0)), (1.95, (0, -D, 0), "i"), (L, (0, -D, 0)))
    [clod(R, c, r, i, (10 * math.sin(i), 5, 10 * math.cos(i)), (r.uniform(-70, 70), r.uniform(110, 190), r.uniform(-70, 70)), H, r.uniform(2, 4.5), MAT["night"], L) for i in range(12)]; return R, c
def moon():
    """The one from between his antlers: it rolls straight on, twenty-four blocks in a second; and the ground stands up white where it has been."""
    L = 2.2; T = 1.0; R, c, r = start("moon", L, 85, 1024); b = R.bone("a", "facing", (0, 30, -24)); LC.globe(R, b, A(0, 30, -24), 20, 9); [R.cube(b, tuple(A(0, 30, -24) + A(27 * math.sin(a) - 4.0, 27 * math.cos(a) - 0.9, -1)), (8.0, 1.8, 2.0), "ring", rot=(0, 0, -math.degrees(a)), pivot=tuple(A(0, 30, -24) + A(27 * math.sin(a), 27 * math.cos(a), 0))) for a in np.arange(22) * 2 * math.pi / 22]
    c.key("a.p", (0, (0, 10, 10), "l"), (T, (0, -4, -376), "l"), (T + 0.10, (0, -70, -392), "l"), (L, (0, -70, -392))); c.key("a", (0, (0, 0, 0), "l"), (T, (0, 0, 300), "l"), (L, (0, 0, 300)))
    for i in range(3):                                                                               # (what it leaves on the air: crescents, one after another, and each falls out of it)
        for j in range(5):
            z = -40 - 74 * j; q = R.bone(f"e{i}{j}", "facing", (0, 30, z), (0, 0, 120 * i + 30 * j)); [R.cube(q, (24 * math.sin(a) - 3.2, 30 + 24 * math.cos(a) - 1.6 * math.sin((a + 0.9) / 1.8 * math.pi), z - 0.8), (6.4, 0.6 + 3.2 * math.sin((a + 0.9) / 1.8 * math.pi), 1.6), ("halo", "moon")[(i + j) % 2], rot=(0, 0, -math.degrees(a)), pivot=(24 * math.sin(a), 30 + 24 * math.cos(a), z)) for a in np.linspace(-0.8, 0.8, 6)]; t = 0.06 + T * (j + 0.4) / 5.2; c.key(f"e{i}{j}.p", (0, (0, -110, 0)), (t, (0, -110, 0)), (t + 0.01, (0, 0, 0), "l"), (t + 0.2, (0, -4, -6)), (t + 0.7, (0, -76, -14), "i"), (L, (0, -90, -14)))
    for i in range(14):
        z = -34 - 26 * i
        for s in (-1, 1): h = r.uniform(12, 25); g = R.bone(f"r{i}_{s + 1}", "facing", (12 * s, 0, z), (0, 0, -20 * s)); R.cube(g, (12 * s - 3, -4, z - 5), (4.4, h + 4, 9), ("nightR", "nightD")[i % 2]); R.cube(g, (12 * s - 3.4, h - 2, z - 5.4), (5.2, 2.6, 9.8), "moon"); t = 0.05 + T * i / 14.5; c.key(f"r{i}_{s + 1}.p", (0, (0, -h - 14, 0)), (t, (0, -h - 14, 0)), (t + 0.09, (0, 3, 0), "o"), (1.45, (0, 0, 0)), (2.05, (0, -h - 14, 0), "i"), (L, (0, -h - 14, 0)))
    return R, c
def thicket():
    """What grows on him grows here. At 0.6 s: antlers, a ring of them, all leaning in."""
    L = 2.6; H = 0.6; R, c, r = start("thicket", L, 86, 512)
    for i in range(8):                                                                               # (each a whole antler: a beam that goes out, turns up, and forks)
        a = 2 * math.pi * i / 7 + 0.2; q = 5 if i == 7 else 15; big = 1.25 if i == 7 else r.uniform(0.85, 1.08); d = A(math.sin(a), 0, math.cos(a)); g = R.bone(f"r{i}", "facing", tuple(q * d)); p = q * d + A(0, -4, 0); k = "antlerD" if i % 2 else "antler"; S = A(d[2], 0, -d[0])
        for j, (o, w, n) in enumerate(((0.75, 4.4, 15), (0.5, 3.8, 13), (0.12, 3.2, 12), (-0.2, 2.6, 11))):
            v = A(0, 1, 0) + d * (o if i < 7 else 0.4 * o); v /= np.linalg.norm(v); n *= big; R.curve(g, tuple(p), OA.aim(*v), 2, n / 1.8, w, w - 0.4, (0, 0, 0), k); p = p + v * n
            if j < 3: t_ = S * (-1) ** (i + j) * 0.8 + d * (0.5 if j % 2 else -0.1) + A(0, 0.75, 0); R.curve(g, tuple(p), OA.aim(*t_), 4, (4.2 - 0.5 * j) * big, 2.6 - 0.3 * j, 0.7, (0, 0, 9 * (-1) ** (i + j)), "antler")
        for m in (-1, 1): R.curve(g, tuple(p), OA.aim(*(S * m * 0.6 + A(0, 1, 0))), 3, 3.6 * big, 2.2, 0.6, (0, 0, -7 * m), "antler")
        h = p[1] + 12; D = h + 14; c.key(f"r{i}.p", (0, (0, -D, 0)), (0.1, (0, -D, 0)), (0.2, (0, 18 - D, 0), "o"), (H - 0.04, (0, 18 - D, 0)), (H + 0.08 + 0.006 * i, (0, 5, 0), "o"), (H + 0.18, (0, 0, 0)), (2.0, (0, 0, 0)), (2.5, (0, -D, 0), "i"), (L, (0, -D, 0)))
    for i in range(10): a = 0.628 * i; x, z = 27 * math.sin(a), 27 * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(5, 9); R.cube(g, (x - w / 2, -4, z - w / 2), (w, 6, w), ("nightD", "rockD", "moss")[i % 3], rot=(16 * math.cos(a), r.uniform(0, 60), -16 * math.sin(a)), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, -6, 0)), (H, (0, -2, 0)), (H + 0.07, (0, 4, 0), "o"), (H + 0.18, (0, 0, 0)), (2.1, (0, 0, 0)), (L, (0, -8, 0)))
    [clod(R, c, r, i, (9 * math.sin(i), 4, 9 * math.cos(i)), (r.uniform(-80, 80), r.uniform(90, 170), r.uniform(-80, 80)), H, r.uniform(3, 5), MAT["night"], L) for i in range(9)]; return R, c
def quill(R, b, x, y, z, s=1.0, k=0):
    """Lying along z, the point ahead."""
    round_(R, b, (x, y, z), 1.5 * s, 22 * s, "quill", "z"); round_(R, b, (x, y, z - 5 * s), 1.7 * s, 4.4 * s, "quillL", "z"); round_(R, b, (x, y, z + 5 * s), 1.7 * s, 3.6 * s, "quillL", "z"); BB.spire(R, b, (x, y, z - 11 * s), (0, 0, -1), 12 * s, 2.6 * s, "quill" if k % 2 else "quillL", 3, twin=False)
def needles():
    """Out of its back, in five files, with a man's width between them: eighteen blocks in 0.3 s. They stay where they stop."""
    L = 2.2; R, c, r = start("needles", L, 87, 512)
    for i in range(5):
        y_ = R.bone(f"y{i}", "facing", (0, 0, 0), (0, -36 + 18 * i, 0))
        for j in range(5): x = r.uniform(-5, 5); y = 24 + r.uniform(-9, 12); b = R.bone(f"n{i}{j}", y_, (x, y, -26)); quill(R, b, x, y, -26, r.uniform(1.0, 1.4), i + j); D = 262 - 44 * j + r.uniform(-8, 8); t = 0.02 * j; e = t + 0.30 * D / 262; c.key(f"n{i}{j}.p", (0, (0, 0, 0)), (t + 0.001, (0, 0, 0)), (e, (0, 8 - y, -D), "l"), (1.6, (0, 8 - y, -D)), (L, (0, -y - 26, -D - 10), "i")); c.key(f"n{i}{j}", (0, (0, 0, 0)), (e, (-22, 0, 0), "l"), (e + 0.05, (-46, 0, 6)), (e + 0.12, (-34, 0, -4)), (e + 0.2, (-38, 0, 0)), (L, (-38, 0, 0)))
        for j in range(3): z = -110 - 66 * j; a = math.radians(-36 + 18 * i); clod(R, c, r, 3 * i + j, (-z * math.sin(a) * -1, 2, z * math.cos(a)), (r.uniform(-40, 40), r.uniform(70, 130), r.uniform(-60, 0)), 0.10 + 0.08 * j, r.uniform(3, 6), MAT["thorn"], L)
    return R, c
def needlefall():
    """They went up a second ago. A shadow of them first - it is their own points - and down at 0.9 s, two blocks and a half about."""
    L = 2.9; H = 0.9; R, c, r = start("needlefall", L, 88, 512)
    for i in range(16): a = 2.4 * i; q = 9.0 * math.sqrt(i); x, z = q * math.sin(a), q * math.cos(a); g = R.bone(f"r{i}", "facing", (x, 0, z), (-90 + r.uniform(-14, 14), 0, r.uniform(-14, 14))); s = r.uniform(1.4, 1.9); quill(R, g, x, 0, z - 6 * s + 14, s, i); t = H - 0.05 + 0.012 * i; c.key(f"r{i}.p", (0, (0, 460, 0), "l"), (t - 0.22, (0, 400, 0), "l"), (t, (0, 0, 0), "l"), (2.2, (0, 0, 0)), (2.8, (0, -60, 0), "i"), (L, (0, -60, 0))); c.key(f"r{i}", (0, (0, 0, 0)), (t, (0, 0, 0)), (t + 0.04, (7, 0, 0), "l"), (t + 0.11, (-4, 0, 0), "l"), (t + 0.2, (0, 0, 0)), (L, (0, 0, 0)))
    for i in range(12): a = 0.524 * i; q = 34; x, z = q * math.sin(a), q * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(4, 7); R.cube(g, (x - w / 2, -3, z - w / 2), (w, 4.6, w), ("soil", "rockD", "leatherD")[i % 3], rot=(12 * math.cos(a), r.uniform(0, 60), -12 * math.sin(a)), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, -5, 0)), (0.05 + 0.04 * i, (0, -5, 0)), (0.14 + 0.04 * i, (0, 0, 0), "o"), (H, (0, 0, 0)), (H + 0.08, (0, 5, 0), "o"), (H + 0.2, (0, 0, 0), "i"), (2.3, (0, 0, 0)), (L, (0, -6, 0)))
    [clod(R, c, r, i, (16 * math.sin(i), 3, 16 * math.cos(i)), (r.uniform(-70, 70), r.uniform(80, 150), r.uniform(-70, 70)), H, r.uniform(3, 6), MAT["thorn"], L) for i in range(12)]; return R, c
def gust(m="thorn", own=True):
    """Both wings at once. What goes ahead of it is the top of the ground, rolled up like a rug: fourteen blocks in 0.6 s, five wide."""
    L = 1.7; T = 0.6; R, c, r = start("gust", L, 89, 512)
    for j in range(8):
        z = -34 - 26 * j; t = 0.02 + T * j / 8
        for i in range(-2, 3):
            x = 17 * i * (1 if own else 0.55 + 0.13 * j) + r.uniform(-3, 3); h = r.uniform(18, 30) * (1.1 - 0.18 * abs(i)) * (0.75 + 0.05 * j); g = R.bone(f"r{j}_{i + 2}", "facing", (x, 0, z)); R.cube(g, (x - 9, -4, z - 3), (18, h * 0.55 + 4, 6), ("soil", "leatherD", "rockD")[(i + j) % 3], rot=(18, 0, -4 * i), pivot=(x, 0, z)); R.cube(g, (x - 8, h * 0.45, z - 5.6), (16, h * 0.42, 5), ("leather", "soil", "turf")[(i + j) % 3], rot=(34, 0, -4 * i), pivot=(x, h * 0.4, z)); D = h + 18; c.key(f"r{j}_{i + 2}.p", (0, (0, -D, 0)), (t, (0, -D, 0)), (t + 0.07, (0, 3, 0), "o"), (t + 0.22, (0, -2, -9)), (t + 0.42, (0, -D, -16), "i"), (L, (0, -D, -16))); c.key(f"r{j}_{i + 2}", (0, (24, 0, 0)), (t, (24, 0, 0)), (t + 0.1, (0, 0, 0), "o"), (t + 0.42, (-46, 0, 0), "i"), (L, (-46, 0, 0)))
    for i in range(12 if own else 0):                                                                # (feathers of its own that it did not need)
        x = r.uniform(-34, 34); b = R.bone(f"f{i}", "facing", (x, 26, -30), (0, 0, r.uniform(-30, 30))); R.cube(b, (x - 2, 25.4, -42), (4, 0.9, 24), ("fth", "fthD", "fthR")[i % 3]); R.cube(b, (x - 0.5, 25.0, -44), (1, 1.7, 30), "quillL"); z = -r.uniform(150, 250); q = r.uniform(0, 0.12); c.key(f"f{i}.p", (0, (0, r.uniform(-8, 14), 0)), (q, (0, 0, 0)), (q + 0.5, (r.uniform(-24, 24), r.uniform(0, 34), z), "o"), (1.3, (r.uniform(-30, 30), -22, z - 24), "i"), (L, (0, -50, z - 24))); c.key(f"f{i}", (0, (0, 0, 0)), (q + 0.5, (0, 0, r.uniform(-260, 260)), "l"), (1.3, (20, 0, r.uniform(-300, 300))), (L, (20, 0, 0)))
    [clod(R, c, r, i, (r.uniform(-36, 36), 3, -30 - 14 * i), (r.uniform(-30, 30), r.uniform(80, 150), -r.uniform(80, 200)), 0.03 + 0.035 * i, r.uniform(3, 7), MAT[m], L) for i in range(14)]; return R, c

def _up(c, n, D, H, stay, L, peep=0.0):
    """Under the ground; the point of it out, if there is to be a warning; all of it, at H; and down again."""
    c.key(n, (0, (0, -D, 0)), *([(peep, (0, -D, 0)), (peep + 0.08, (0, 12 - D, 0), "o"), (H - 0.04, (0, 12 - D, 0))] if peep else [(max(0.001, H - 0.07), (0, -D, 0))]), (H + 0.06, (0, 4, 0), "o"), (H + 0.15, (0, 0, 0)), (stay, (0, 0, 0)), (min(L - 0.02, stay + 0.4), (0, -D, 0), "i"), (L, (0, -D, 0)))
KN = (("bam", "bamO", "bam"), ("bamD", "bam", "bam"), ("bam", "bam", "bamD"))
def shoots():
    """Out of the ground, cut on the slant, at 0.6 s: two blocks about."""
    L = 2.6; H = 0.6; R, c, r = start("shoots", L, 91, 512)
    for i in range(11): a = 2.4 * i; q = 0 if i == 0 else 7 + 2.2 * i; x, z = q * math.sin(a), q * math.cos(a); h = r.uniform(30, 46) * (1.3 if i == 0 else 1); g = R.bone(f"r{i}", "facing", (x, 0, z)); WD.cane(R, g, (x, -6, z), (r.uniform(-6, 6) - 0.8 * z, 0, r.uniform(-6, 6) + 0.8 * x), h, r.uniform(4.6, 6.2), cut=True, seg=11.0, leaves=2 if i % 4 == 1 else 0, r=r, kinds=KN[i % 3]); _up(c, f"r{i}.p", h + 22, H + 0.006 * i, 2.0 + 0.02 * i, L, 0.10 + 0.02 * i)
    for i in range(9): a = 0.698 * i; q = r.uniform(18, 32); x, z = q * math.sin(a), q * math.cos(a); g = R.bone(f"q{i}", "facing", (x, 0, z)); w = r.uniform(5, 9); R.cube(g, (x - w / 2, -4, z - w / 2), (w, 6, w), ("soil", "moss", "rockD")[i % 3], rot=(r.uniform(-20, 20), r.uniform(0, 90), 0), pivot=(x, 0, z)); c.key(f"q{i}.p", (0, (0, -4, 0)), (H, (0, 0, 0)), (H + 0.06, (0, 4, 0)), (H + 0.16, (0, 0.5, 0), "i"), (2.1, (0, 0, 0)), (L, (0, -7, 0)))
    [clod(R, c, r, i, (6 * math.sin(i), 4, 6 * math.cos(i)), (r.uniform(-90, 90), r.uniform(90, 170), r.uniform(-90, 90)), H, r.uniform(3, 5), MAT["grove"], L) for i in range(9)]; return R, c
def palisade():
    """The wall he sits behind: up in a quarter of a second, a third of the way round him, and every stalk of it pointed at you."""
    L = 3.9; R, c, r = start("palisade", L, 92, 512)
    for i in range(15): a = math.radians(-63 + 9 * i); q = 66 + (5 if i % 2 else 0); x, z = q * math.sin(a), -q * math.cos(a); h = r.uniform(34, 50) - 0.10 * abs(i - 7) ** 2; t = 10 + 8 * (i % 2); g = R.bone(f"r{i}", "facing", (x, 0, z)); WD.cane(R, g, (x, -6, z), (t * math.cos(a), 0, t * math.sin(a)), h, r.uniform(7.0, 8.6), cut=True, seg=12.0, leaves=2 if i % 5 == 2 else 0, r=r, kinds=KN[i % 3]); _up(c, f"r{i}.p", h + 24, 0.16 + 0.012 * abs(i - 7), 3.4, L)
    for j, y in enumerate((14, 26)):
        for i in range(14): a = math.radians(-58.5 + 9 * i); q = 69 + 0.24 * y; x, z = q * math.sin(a), -q * math.cos(a); g = R.bone(f"q{j}_{i}", "facing", (x, y, z), (0, math.degrees(a), 0)); R.cube(g, (x - 6.6, y - 1.1, z - 5.6), (13.2, 2.2, 2.2), "cord", rot=(0, 0, 9 * (-1) ** i), pivot=(x, y, z)); _up(c, f"q{j}_{i}.p", 60, 0.24, 3.4, L)
    [clod(R, c, r, i, (62 * math.sin(-0.9 + 0.2 * i), 3, -62 * math.cos(-0.9 + 0.2 * i)), (r.uniform(-40, 40), r.uniform(80, 140), r.uniform(-90, -20)), 0.16, r.uniform(3, 5), MAT["grove"], L) for i in range(9)]; return R, c
def arm():
    """One arm of the wood that goes round him: sixteen blocks of it, up together at 0.35 s, down again a moment after."""
    L = 1.35; H = 0.35; R, c, r = start("arm", L, 93, 512)
    for i in range(15): z = -46 - 15.4 * i; x = 5 * (-1) ** i + r.uniform(-2, 2); h = r.uniform(26, 42); g = R.bone(f"r{i}", "facing", (x, 0, z)); WD.cane(R, g, (x, -6, z), (r.uniform(-12, 12), 0, 11 * (-1) ** i), h, r.uniform(4.8, 6.4), cut=True, seg=13.0, r=r, kinds=KN[i % 3]); _up(c, f"r{i}.p", h + 20, H + 0.004 * i, 0.78 + 0.008 * i, L, 0.05)
    for i in range(8): z = -50 - 29 * i; g = R.bone(f"q{i}", "facing", (0, 0, z)); w = r.uniform(7, 11); R.cube(g, (-w / 2, -4, z - w / 2), (w, 6.4, w), ("soil", "moss")[i % 2], rot=(r.uniform(-18, 18), r.uniform(0, 90), 0), pivot=(0, 0, z)); c.key(f"q{i}.p", (0, (0, -4, 0)), (H, (0, 0, 0)), (H + 0.06, (0, 4, 0)), (H + 0.16, (0, 0, 0), "i"), (0.9, (0, 0, 0)), (L, (0, -8, 0)))
    return R, c
def flung(): R, c, r = start("flung", 1.0, 94, 256); b = R.bone("fly", "facing", (0, 0, 0)); t = R.bone("turn", b, (0, 0, 0)); WD.cane(R, t, (0, -22, 0), (0, 0, 0), 40, 6.0, cut=True, seg=10.0, leaves=4, r=r, kinds=KN[1]); c.key("turn", (0, (0, 0, 0)), (1.0, (-900, 0, 30), "l")); return R, c
def disc_(R, b, p, s=1.0):
    """Three plates of his mane, caught in one another: that is how they fly."""
    x, y, z = p
    for k in range(3):
        for o, d, kind in (((-4.2, -0.9, 2), (8.4, 1.8, 13), "blk"), ((-3.0, -0.8, 15), (6.0, 1.6, 4), "blkD"), ((-1.6, -0.7, 19), (3.2, 1.4, 3), "blkL"), ((-0.9, -1.5, 1), (1.8, 3.0, 17), "gild"), ((-4.6, -0.6, 3), (0.8, 1.2, 13), "blkL"), ((3.8, -0.6, 3), (0.8, 1.2, 13), "blkL")): R.cube(b, tuple(A(x, y, z) + A(*o) * s), tuple(A(*d) * s), kind, rot=(0, 120 * k, 0), pivot=p)
    round_(R, b, p, 3.2 * s, 3.4 * s, "blkL", "y")
def disc(): L = 7.5; R, c, r = start("disc", L, 95, 256); t = R.bone("tilt", "facing", (0, 15, 0)); b = R.bone("turn", t, (0, 15, 0)); disc_(R, b, (0, 15, 0), 1.0); c.key("turn", (0, (0, 0, 0)), (L, (0, 1080 * L, 0), "l")); c.wave("tilt", (9, 0, 7), 5, (0, 0, 0.25)); return R, c
def wheel():
    """All of them, all the way round: out thirteen blocks by 0.6 s, a moment there, and home the way they went (0.75 - 1.35)."""
    L = 1.6; R, c, r = start("wheel", L, 96, 512)
    for i in range(8):
        y_ = R.bone(f"y{i}", "facing", (0, 0, 0), (0, 45 * i, 0)); f = R.bone(f"f{i}", y_, (0, 15, -14)); t = R.bone(f"t{i}", f, (0, 15, -14)); disc_(R, t, (0, 15, -14), 0.92); c.key(f"t{i}", (0, (0, 0, 0)), (L, (0, 1300 * L, 0), "l")); c.key(f"f{i}.p", (0, (0, 6, 0)), (0.6, (0, 0, -200), "o"), (0.75, (0, 0, -200)), (1.35, (0, 10, 0), "i"), (1.36, (0, -90, 0), "l"), (L, (0, -90, 0)))
        for j in range(5): z = -44 - 34 * j; g = R.bone(f"g{i}_{j}", y_, (0, 0, z)); [R.cube(g, (3 * q - 2.2, -4, z - 6), (4.4, 6.5 + r.uniform(0, 4), 12), ("rockD", "soil")[(i + j) % 2], rot=(0, 0, -26 * q), pivot=(3 * q, 0, z)) for q in (-1, 1)]; q = 0.05 + 0.10 * j; c.key(f"g{i}_{j}.p", (0, (0, -12, 0)), (q, (0, -12, 0)), (q + 0.07, (0, 2, 0), "o"), (q + 0.14, (0, 0, 0)), (1.25, (0, 0, 0)), (1.55, (0, -12, 0), "i"), (L, (0, -12, 0)))
    return R, c
def rolling(name, r0, t, n, far, L, ks, seed, trail):
    """A wheel on its rim. ks: (when, how far along, height)."""
    R, c, r = start(name, L, seed, 512); f = R.bone("f", "facing", (0, r0, 0)); w = R.bone("w", f, (0, r0, 0)); BW.cog(R, w, (0, r0, 0), r0 * 0.86, t, "cog", n, "x", "stl", 3, 0.24); R.cube(w, (-t * 0.36, r0 - 2, -r0 * 0.6), (t * 0.72, 4, r0 * 1.2), "brz"); c.key("f.p", *[(a, (0, y, -z), *e) for a, z, y, *e in ks]); c.key("w", *[(a, (z / r0 * 57.3, 0, 0), *e) for a, z, y, *e in ks]); c.key("f", *[(a, (0, 0, 3 if i % 2 else -3)) for i, (a, *_) in enumerate(ks)])
    for i, (tt, z) in enumerate(trail): slab(R, c, r, 2 * i, r0 * 0.34 + t * 0.5, -z, -90 + r.uniform(-20, 20), r0 * 0.6, r0 * 0.22, 4, tt, 40, MAT["works"], L, L * 0.72); slab(R, c, r, 2 * i + 1, -r0 * 0.34 - t * 0.5, -z + 6, 90 + r.uniform(-20, 20), r0 * 0.6, r0 * 0.2, 4, tt, 40, MAT["works"], L, L * 0.75)
    return R, c
def cog():
    """Out fifteen blocks in 0.75 s; it stands there, still going round, to 1.15; and it comes back (1.8)."""
    return rolling("cog", 21, 7, 12, 240, 2.2, ((0, 0, 0), (0.75, 240, 0, "o"), (0.95, 244, 0), (1.15, 236, 0), (1.8, 0, 0, "i"), (2.0, -30, -20), (2.2, -34, -60, "i")), 101, [(0.08 + 0.09 * i, 40 + 40 * i) for i in range(5)])
def greatcog():
    """As tall as he is. Out of the ground twelve blocks behind him by 0.4 s, across by 1.2 s, and into it on the other side."""
    return rolling("greatcog", 42, 13, 16, 380, 1.8, ((0, -186, -96), (0.40, -190, 0, "o"), (0.48, -194, 0), (1.20, 190, 0, "l"), (1.45, 228, -50, "l"), (1.6, 240, -100, "l"), (1.8, 240, -110)), 102, [(0.52 + 0.066 * i, -170 + 34 * i) for i in range(11)])
def steam():
    """Out of its belly and along the ground, eleven blocks in 0.35 s, for most of a second; it thins, and lies down."""
    L = 1.7; R, c, r = start("steam", L, 103, 512)
    for i in range(34):
        g = i % 17; t0 = 0.03 * g + 0.25 * (i // 17); a = math.radians(r.uniform(-17, 17)); far = r.uniform(120, 184); s = r.uniform(11, 19); d = A(math.sin(a), 0, -math.cos(a)); p = A(0, 26, -10); b = R.bone(f"p{i}", "facing", tuple(p)); [R.cube(b, tuple(p + o - u / 2), (u, u * 0.8, u), "stm" if (i + j) % 3 else "stmD", rot=tuple(r.uniform(-40, 40, 3)), pivot=tuple(p + o)) for j in range(5) for o, u in ((r.uniform(-0.5, 0.5, 3) * s, s * r.uniform(0.5, 0.85)),)]
        hi = r.uniform(-12, 14); c.key(f"p{i}.p", (0, (0, -70, 0)), (max(0.001, t0), (0, -70, 0), "l"), (t0 + 0.02, (0, 0, 0), "l"), (t0 + 0.34, (d[0] * far, hi, d[2] * far), "o"), (min(L - 0.05, t0 + 0.80), (d[0] * far * 1.10, hi * 0.4 - 12, d[2] * far * 1.10)), (L, (d[0] * far * 1.12, -52, d[2] * far * 1.12), "i")); c.key(f"p{i}", (0, Z0), (L, tuple(r.uniform(-160, 160, 3)), "l"))
    [clod(R, c, r, i, (r.uniform(-14, 14), 1, -r.uniform(30, 150)), (r.uniform(-60, 60), r.uniform(40, 90), -r.uniform(40, 110)), 0.06 + 0.02 * i, r.uniform(2.5, 4.5), MAT["works"], L) for i in range(10)]; return R, c
Z0 = (0, 0, 0)
def flung_all(name, seed, make, n, up, L=2.4, y0=50, out=(40, 120)):
    """n things thrown from the height of his back; each turns as it goes, strikes the ground, and lies there a while."""
    R, c, r = start(name, L, seed, 512); G = 260
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-0.3, 0.3)) / n; v = r.uniform(*out); vy = r.uniform(*up); p = (8 * math.sin(a), y0, 8 * math.cos(a)); b = R.bone(f"q{i}", "facing", p); lie = make(R, b, p, i, r); T = (vy + math.sqrt(vy * vy + 2 * G * (y0 - lie))) / G; ks = [(0, Z0)]; m = 8
        for j in range(1, m + 1): t = T * j / m; ks.append((t, (v * math.sin(a) * t, vy * t - G * t * t / 2, v * math.cos(a) * t), "l"))
        e = ks[-1][1]; ks += [(T + 0.10, (e[0] * 1.05, e[1] + 5, e[2] * 1.05), "o"), (T + 0.20, (e[0] * 1.08, e[1], e[2] * 1.08), "i"), (max(L - 0.35, T + 0.25), (e[0] * 1.08, e[1], e[2] * 1.08)), (L, (e[0] * 1.08, e[1] - 26, e[2] * 1.08), "i")]; c.key(f"q{i}.p", *ks); w = 360 * r.integers(1, 3) * r.choice((-1, 1)); f = r.uniform(-14, 14); c.key(f"q{i}", (0, Z0), (T, (w + f, r.uniform(-90, 90), 0), "l"), (T + 0.2, (w + f * 0.4, 0, f)), (L, (w + f * 0.4, 0, f)))
    return R, c
def cogs():
    def one(R, b, p, i, r):
        if i % 4 == 3: R.curve(b, p, (0, 40 * i, 80), 13, 4.4, 3.2, 2.2, (-29, 5, 3), "spr", 0.9, 0.7); return 4
        s = r.uniform(5, 10); BW.cog(R, b, p, s, 2.4, ("cog", "brzL", "stl")[i % 3], 10, "y", "cogD", 2, 0.26); return 3
    return flung_all("cogs", 104, one, 13, (60, 190), y0=56)
def timbers():
    def one(R, b, p, i, r):
        if i == 0: round_(R, b, p, 2.0, 46, "hulL", "x"); [R.cube(b, (p[0] - 18 + 9 * k, p[1] - 0.5, p[2]), (8.6, 0.9, 17 - 4 * (k % 2)), ("sailc", "sailD")[k % 2]) for k in range(4)]; return 3
        L = r.uniform(18, 34); w = r.uniform(3.4, 5); R.cube(b, tuple(A(*p) - [L / 2, 0.8, w / 2]), (L, 1.7, w), ("hul", "hulD", "hulL")[i % 3]); i % 3 == 0 and R.cube(b, tuple(A(*p) + [L * 0.2, 0.6, -5]), (2.4, 2.0, 10), "hulD"); i % 5 == 1 and BW.coral(R, b, A(*p) + [L * 0.3, 1, 0], (0.2, 1, 0), 1.0, "cor", r); return 2
    return flung_all("timbers", 105, one, 15, (70, 210), y0=54, out=(50, 130))
def froth(R, c, r, k, x, z, s, t, L, stay):
    b = R.bone(f"h{k}", "facing", (x, 0, z))
    for j in range(7): a = j * 2.4 + k; q = 0.62 * s * math.sqrt(j / 7); u = s * r.uniform(0.38, 0.62); y = 0.62 * s * (1 - (q / (0.72 * s)) ** 2) * r.uniform(0.5, 1); p = A(x + q * math.cos(a), y, z + q * math.sin(a)); R.cube(b, tuple(p - u / 2), (u, u * 0.9, u), ("frt", "frt", "frt", "frtD")[j % 4], rot=tuple(r.uniform(-40, 40, 3)), pivot=tuple(p))
    c.key(f"h{k}.p", (0, (0, -2.2 * s, 0)), (t, (0, -2.2 * s, 0)), (t + 0.16, (0, 2, 0), "o"), *[(t + 0.16 + 0.55 * j, (r.uniform(-1, 1), r.uniform(-2.2, 0.8), r.uniform(-1, 1))) for j in range(1, int((stay - t - 0.2) / 0.55))], (stay, (0, -1.5, 0)), (L, (0, -2.4 * s, 0), "i"))
def foam():
    """Where it spat: a bed of froth, two blocks about, working like yeast. Four seconds, and it goes down into the ground."""
    L = 4.8; R, c, r = start("foam", L, 106, 256)
    for i in range(20): a = i * 2.4; q = 37 * math.sqrt((i + 0.4) / 20); froth(R, c, r, i, q * math.cos(a), q * math.sin(a), r.uniform(11, 16) * (1.15 - 0.4 * q / 37), 0.03 + 0.0028 * q, L, 4.0 + r.uniform(0, 0.3))
    return R, c
def spat():
    R, c, r = start("spat", 1.0, 107, 256); b = R.bone("fly", "facing", Z0); t = R.bone("turn", b, Z0)
    for i in range(12): s = r.uniform(6, 13) * (1 - 0.03 * i); p = r.uniform(-7, 7, 3) + [0, 0, 2.6 * i]; R.cube(t, tuple(p - s / 2), (s, s, s), ("frt", "frt", "frtD")[i % 3], rot=tuple(r.uniform(-40, 40, 3)), pivot=tuple(p))
    c.key("turn", (0, Z0), (1.0, (0, 0, 420), "l")); return R, c
BEND = -10
def pincer():
    """The ground lifts and splits over it; at 0.7 s the claw is through, open, as high as three men; it shuts at 0.95 and goes back."""
    L = 2.0; R, c, r = start("pincer", L, 108, 512); m = MAT["wreck"]
    for i in range(9): a = 2 * math.pi * i / 9; x, z = 26 * math.sin(a), 26 * math.cos(a); slab(R, c, r, i, x, z, -math.degrees(a) + 180, r.uniform(14, 18), r.uniform(9, 14), 6, 0.66, 42, m, L, 1.35)
    for i in range(6): a = 2 * math.pi * i / 6; x, z = 13 * math.sin(a), 13 * math.cos(a); b = R.bone(f"w{i}", "facing", (x, 0, z)); R.cube(b, (x - 8, -5, z - 6), (16, 8, 12), ("soil", "hulD")[i % 2], rot=(10 * math.cos(a), 60 * i, 10), pivot=(x, 0, z)); c.key(f"w{i}.p", (0, (0, -9, 0)), *[(0.12 + 0.11 * j, (r.uniform(-1, 1), (-4, 0)[j % 2] + 0.5 * j, 0)) for j in range(5)], (0.66, (0, 3, 0)), (0.74, (22 * math.sin(a), 8, 22 * math.cos(a)), "o"), (0.95, (28 * math.sin(a), -9, 28 * math.cos(a)), "i"), (L, (28 * math.sin(a), -14, 28 * math.cos(a))))
    aim = BW.aim; A_ = R.bone("arm", "facing", Z0); blob(R, A_, (0, -4, 0), (17, 30, 15), "clawD"); blob(R, A_, (0, 17, 0), (27, 26, 19), "claw"); blob(R, A_, (0, 18, -5), (18, 20, 12), "clawL"); [R.curve(A_, (13 * s, 10 + 6 * j, 2), aim(s, 0.5, 0.1), 2, 3.4, 4, 1.2, Z0, "tip") for s in (-1, 1) for j in range(3)]
    for s, n in ((-1, "fa"), (1, "fb")):
        f = R.bone(n, A_, (8 * s, 28, 0)); w0 = 12.5 if s < 0 else 10.5; R.curve(f, (8 * s, 26, 0), aim(0.62 * s, 1, 0), 8, 8.0, w0, 2.6, (0, 0, BEND * s), "claw", 10, 2.4); q, rt = A(8 * s, 26, 0), A(*aim(0.62 * s, 1, 0))
        for j in range(8):
            ax = K.TT.axis(tuple(rt)); inn = A(-ax[1] * s, ax[0] * s, 0); w_ = w0 + (2.6 - w0) * j / 7; o = q + ax * 4 + inn * w_ * 0.5; j and R.cube(f, tuple(o - [1.5, 1.7, 1.5]), (3.0, 3.4 - 0.2 * j, 3.0), "tusk", rot=(0, 0, 30 * s), pivot=tuple(o)); q = q + ax * 8.0 * 0.82; rt = rt + [0, 0, BEND * s]
        c.key(n, (0, (0, 0, 0)), (0.62, (0, 0, 4 * s)), (0.76, (0, 0, 16 * s), "o"), (0.88, (0, 0, 16 * s)), (0.96, (0, 0, -9 * s), "i"), (L, (0, 0, -7 * s)))
    c.key("arm.p", (0, (0, -110, 0)), (0.60, (0, -96, 0)), (0.72, (0, 6, 0), "o"), (0.90, (0, 2, 0)), (1.15, (0, 0, 0)), (1.6, (0, -110, 0), "i"), (L, (0, -120, 0))); c.key("arm", (0, Z0), (0.7, (4, 0, 3)), (1.6, (-3, 14, -3))); [clod(R, c, r, i, (r.uniform(-16, 16), 2, r.uniform(-16, 16)), (r.uniform(-90, 90), r.uniform(110, 190), r.uniform(-90, 90)), 0.68, r.uniform(3.5, 7), m, L) for i in range(14)]; return R, c
MODELS = {"hv_cog": cog, "hv_greatcog": greatcog, "hv_steam": steam, "hv_cogs": cogs, "hv_timbers": timbers, "hv_foam": foam, "hv_chunk_foam": spat, "hv_pincer": pincer, "hv_shoots": shoots, "hv_palisade": palisade, "hv_arm": arm, "hv_chunk_grove": flung, "hv_disc": disc, "hv_wheel": wheel, "hv_bellow": lambda: gust("mail", False), "hv_spears": spears, "hv_host": host, "hv_steed": steed, "hv_hoof": hoof, "hv_moon": moon, "hv_thicket": thicket, "hv_needles": needles, "hv_needlefall": needlefall, "hv_gust": gust, "hv_jet": jet, "hv_geyser": geyser, "hv_wave": wave, "hv_spill": spill, "hv_rank": rank, "hv_rankfall": rankfall, "hv_march": march, "hv_arrow": arrow, "hv_bolt": bolt, "hv_roots": roots, "hv_skyfall": skyfall, "hv_shard": shard, "hv_pour": pour, "hv_visage": visage, "hv_scenery": scenery, "hv_wingbone": wingbone, "hv_judge": judge, **{f"hv_crack_{m}": (lambda m=m: crack(m)) for m in MAT}, **{f"hv_burst_{m}": (lambda m=m: burst(m)) for m in MAT}, "hv_ring_clay": lambda: ring("clay"), **{f"hv_sweep_{m}_{s}": (lambda m=m, s=s: sweep(m, s)) for m in MAT for s in "rl"}, "hv_chunk_earth": lambda: chunk("earth"), "hv_chunk_coal": lambda: chunk("coal"), "hv_chunk_frost": lambda: chunk("frost"), "hv_spire": spires, "hv_shatter": shatter, "hv_draw": draw, "hv_aval": aval, "hv_rock": rock, "hv_hill": hill, "hv_breath": breath, "hv_prop": prop,
          "hv_pillar": pillar, "hv_floe": floe, "hv_plate": plate, "hv_inner": lambda: plates(((26, 6), (54, 10))), "hv_outer": lambda: plates(((92, 14), (126, 18), (154, 20))), "hv_bomb": bomb, "hv_chunk_bomb": chunkbomb, "hv_chunk_fury": lambda: chunk("fury"), "hv_furrow": furrow, "hv_quills": quills, "hv_prow": prow, "hv_gore": gore, "hv_quake": quake,
          "hv_fan": fan, "hv_sack": sack, "hv_bone": bone, "hv_chunk_bone": chunkbone, "hv_pup": pup, "hv_bite": bite, "hv_shot": shot, "hv_volley": volley}
for _k in ("crack", "sweep"): [MODELS.pop(f"hv_{_k}_wood{e}", 0) for e in ("", "_r", "_l")]
[MODELS.pop(n) for n in ("hv_crack_loot",)]

def write(rp, bp, bw_rp, bw_bp):
    load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); n = {}
    def save(o, *p): f = os.path.join(*p); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(o, open(f, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    for name, make in MODELS.items():
        R, c = make(); geo = R.build(f"geometry.bw.{name}", os.path.join(rp, "textures", "entity", f"bw_{name}.png"), (60, 40)); an = c.json(1.5); an["loop"] = "hold_on_last_frame"; an["bones"]["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}
        if name in FLY:
            t = f"math.clamp(query.life_time / {FLY[name]}, 0, 1)"; s = "math.max(query.property('bw:size'), 0.1)"; hi = 26 if name == "hv_hill" else 34; an["bones"]["fly"] = {"position": [0, f"({'78' if name != 'hv_hill' else '104'} * (1 - {t}) + {hi} * 4 * {t} * (1 - {t})) / {s}", f"-16 * query.property('bw:pitch') * {t} / {s}"]}
        save(geo, rp, "models", "entity", f"bw_{name}.geo.json"); save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": an}}, rp, "animations", f"bw_{name}.animation.json")
        e = json.loads(json.dumps(load(bw_rp, "entity", "bw_flow_river.entity.json")).replace("flow_river", name)); d = e["minecraft:client_entity"]["description"]; d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x]; d["textures"] = {"default": f"textures/entity/bw_{name}"}; save(e, rp, "entity", f"bw_{name}.entity.json")
        save({"format_version": "1.8.0", "render_controllers": {f"controller.render.bw.{name}": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], **({"ignore_lighting": True} if name in ("hv_breath", "hv_chunk_coal", "hv_plate", "hv_inner", "hv_outer", "hv_shot", "hv_moon", "hv_hoof", "hv_steam", "hv_foam", "hv_chunk_foam") else {})}}}, rp, "render_controllers", f"bw_{name}.render_controllers.json")
        b = json.loads(json.dumps(load(bw_bp, "entities", "flow_river.json")).replace("flow_river", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = round(c.L + 0.15, 2); save(b, bp, "entities", f"bw_{name}.json"); n[name] = (len(R.bones), R.count)
    return n
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; want = sys.argv[2:] or [k for k in MODELS if "_l" != k[-2:]]; os.makedirs(out, exist_ok=True); rows = []
    LOOK = {"cog": ((0.2, 0.75, 1.4, 1.75), 0.8, (0, 20, -120)), "greatcog": ((0.25, 0.6, 0.85, 1.2), 0.5, (0, 40, 0)), "steam": ((0.12, 0.35, 0.8, 1.4), 0.9, (0, 20, -100)), "cogs": ((0.1, 0.35, 0.8, 1.8), 1.0, (0, 50, 0)), "timbers": ((0.1, 0.35, 0.8, 1.8), 1.0, (0, 50, 0)), "foam": ((0.1, 0.4, 2.0, 4.4), 2.0, (0, 10, 0)), "pincer": ((0.4, 0.74, 0.96, 1.3), 1.4, (0, 40, 0)), "shoots": ((0.3, 0.64, 1.0, 2.2), 1.7, (0, 35, 0)), "palisade": ((0.14, 0.3, 1.0, 3.6), 1.1, (0, 30, -40)), "arm": ((0.2, 0.42, 0.7, 1.0), 0.7, (0, 25, -140)), "disc": ((0.0, 0.03, 0.06, 0.1), 3, (0, 15, 0)), "wheel": ((0.1, 0.35, 0.7, 1.2), 0.5, (0, 20, 0)), "bellow": ((0.1, 0.25, 0.45, 0.8), 0.7, (0, 25, -120)), "spears": ((0.3, 0.64, 1.0, 2.2), 1.7, (0, 35, 0)), "host": ((0.35, 0.8, 1.2, 1.8), 0.6, (0, 40, -160)), "steed": ((0.1, 0.5, 3.2), 1.5, (0, 10, -10)), "hoof": ((0.4, 0.86, 1.1, 1.7), 1.5, (0, 45, 0)), "moon": ((0.05, 0.4, 0.8, 1.2), 0.7, (0, 30, -190)), "thicket": ((0.4, 0.66, 1.0, 2.2), 1.6, (0, 30, 0)), "needles": ((0.04, 0.14, 0.3, 1.0), 0.8, (0, 20, -140)), "needlefall": ((0.7, 0.85, 1.0, 1.5), 1.3, (0, 50, 0)), "gust": ((0.1, 0.25, 0.45, 0.8), 0.85, (0, 25, -120)), "jet": ((0.08, 0.2, 0.55, 0.95), 1.0, (0, 30, -110)), "geyser": ((0.5, 0.88, 1.1, 1.5), 1.5, (0, 45, 0)), "wave": ((0.3, 0.8, 1.4, 2.0), 0.55, (0, 30, -140)), "spill": ((0.1, 0.25, 0.4, 0.8), 1.7, (0, 30, -30)), "rank": ((0.2, 0.6, 1.4, 1.6), 1.4, (0, 25, 0)), "rankfall": ((0.05, 0.25, 0.6, 1.2), 1.0, (0, 25, -40)), "march": ((0.5, 0.9, 1.6, 2.4), 0.6, (0, 30, -140)), "arrow": ((0.05, 0.18, 0.3, 0.6), 0.75, (0, 30, -170)), "bolt": ((0.08, 0.2, 0.36, 1.0), 0.75, (0, 30, -170)), "roots": ((0.4, 0.66, 1.0, 2.2), 1.8, (0, 30, 0)), "skyfall": ((0.6, 0.9, 1.05, 2.0), 1.3, (0, 60, 0)), "shard": ((0.4, 0.72, 0.85, 1.1), 1.7, (0, 45, 0)), "pour": ((0.5, 0.75, 0.86, 1.2), 0.75, (0, 40, 0)), "visage": ((0.02, 0.2, 0.5, 0.9), 1.9, (0, 55, 0)), "scenery": ((0.4, 1.0, 6.0, 10.7), 0.5, (0, 60, 0)), "wingbone": ((0.4, 0.75, 0.85, 1.6), 1.9, (0, 45, 0)), "judge": ((0.05, 0.12, 0.5, 1.2), 1.6, (0, 45, 0)), "fan": ((0.05, 0.2, 0.4, 1.0), 1.1, (0, 16, -90)), "sack": ((0.0,), 4, (0, 16, 0)), "bone": ((0.1, 0.3, 0.6, 2.0), 5, (0, 12, 0)), "pup": ((0.05, 0.3, 0.7, 1.1), 1.4, (0, 12, -110)), "bite": ((0.04, 0.12, 0.5, 1.3), 3, (0, 8, -50)), "shot": ((0.02, 0.08, 0.2, 0.5), 1.3, (0, 30, -90)), "volley": ((0.4, 0.8, 1.0, 1.5), 0.62, (0, 50, 0)), "crack": ((0.06, 0.14, 0.4, 1.6), 1.5, (0, 14, -78)), "burst": ((0.05, 0.12, 0.4, 1.6), 2.1, (0, 14, 0)), "ring": ((0.1, 0.25, 0.42, 0.7), 1.0, (0, 6, 0)), "sweep": ((0.1, 0.2, 0.35, 0.6), 1.5, (0, 14, -40)), "chunk": ((0.0, 0.2, 0.4, 0.6), 5, (0, 0, 0)), "hill": ((0.0, 0.3, 0.6, 0.9), 1.9, (0, 10, 0)), "breath": ((0.15, 0.6, 1.2, 2.0), 1.5, (0, 22, -55)), "spire": ((0.3, 0.5, 0.7, 3.0), 2.6, (0, 30, 0)), "shatter": ((0.0, 0.1, 0.3, 0.8), 1.9, (0, 26, 0)), "draw": ((0.2, 0.4, 0.6, 0.9), 1.5, (0, 28, -70)), "aval": ((0.25, 0.5, 0.85, 1.4), 0.95, (0, 20, -130)), "pillar": ((0.05, 0.3, 5.0, 12.8), 2.6, (0, 26, 0)), "floe": ((0.1, 0.8, 1.2, 1.4), 1.7, (0, 10, -75)), "plate": ((0.3, 0.55, 0.9, 1.4), 3.0, (0, 14, 0)), "inner": ((0.4, 0.75, 1.1, 1.5), 1.6, (0, 10, 0)), "outer": ((0.4, 0.75, 1.1, 1.5), 0.85, (0, 10, 0)), "bomb": ((0.05, 0.3, 1.0, 1.6), 6, (0, 11, 0)), "furrow": ((0.3, 0.9, 1.6, 1.8), 1.0, (0, 14, -118)), "quills": ((0.1, 0.25, 0.6, 1.8), 1.3, (0, 10, 0)), "prow": ((0.1, 0.3, 0.6, 1.0), 2.4, (0, 14, -20)), "quake": ((0.06, 0.2, 0.6, 1.7), 1.0, (0, 14, 0)), "gore": ((0.15, 0.4, 0.8, 1.8), 1.0, (0, 40, -120)), "rock": ((0.0, 0.3, 5.0, 11.8), 3.6, (0, 16, 0)), "prop": ((0.35, 0.7, 0.86, 1.6), 1.5, (0, 45, 0))}
    for nm in want:
        R, c = MODELS[nm](); g = R.build("geometry.x", f"{out}/{nm}.png", (60, 40))["minecraft:geometry"][0]; im = Image.open(f"{out}/{nm}.png"); ts, sc, ce = LOOK[nm.split("_")[1]]; print(nm, len(R.bones), "bones", R.count, "cubes", round(R.used, 2), len(json.dumps(c.json(1.5))) // 1000, "KB")
        for t in ts: p = c.pose(t); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos); up = P[..., 1].mean(1) > (-0.5 if len(ts) and nm not in ("hv_hill",) and "chunk" not in nm else -999); P, U, L = P[up], U[up], L[up]; rows.append(G.label(G.shot(P, U, L, im, im.size, yaw=35, pitch=20, size=(300, 230), scale=sc, centre=ce, ss=1, lit=not any(q in nm for q in ("steam", "foam"))), f"{nm} {t}", 12))
    G.cells(rows, 8).save(f"{out}/fx.png")
