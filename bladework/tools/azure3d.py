"""The Azure Dragon, built anew: the great wave of the old prints risen up as a dragon of the East, not a drake - no wings; a body as long as a serpent's, scaled in rows,
its belly in broad pale scutes; a stag's antlers, a camel's brow, round golden eyes; whiskers as long as its neck, a beard and
a mane that stream behind it; four short strong legs with an eagle's feet; a comb of waves down its back, a tail like a brush of foam.

It keeps the rig that flow.js, coil.js and descent.js steer (body0..39, head, jaw: tools/dragon3d.py), and adds joints of its
own: shoulder, elbow, wrist and two to a toe; four to a whisker, three to a lock of the mane, two to the tail's strands.
Every joint is a rounded block that both its limbs run into, so that nothing opens when it bends.

    BW_DRAGON_SEGS=40 python3 tools/azure3d.py out.png             # a preview
    BW_DRAGON_SEGS=40 python3 tools/azure3d.py --write <RP>
"""
import math, os, sys
os.environ.setdefault("BW_DRAGON_SEGS", "40")
import numpy as np
from PIL import Image
import dragon3d as D
from dragon3d import box, chain, rod, bone, frame_of, pitch, yaw, roll, I3, sides2, X, BONES, SEG, SEGS, Z0, unit, spline

# the inks of the Azure cut (elemfx.stroke_azure_tide): indigo, Prussian blue, the pale blue wash, the paper itself for foam
NAVY, DEEP, COBALT, ROYAL, AZ, AZ2, SKY, CY, ICE, PAPER, CREAM = (14, 28, 64), (17, 34, 76), (20, 44, 92), (22, 52, 106), (32, 82, 146), (47, 103, 163), (124, 178, 206), (176, 204, 212), (190, 216, 218), (226, 228, 216), (246, 240, 222)
GOLDD, GOLD, GOLDL, SUN = (150, 112, 62), (196, 154, 88), (224, 192, 130), (244, 222, 168)
D.MATS = {"back": (NAVY, NAVY, DEEP, COBALT, ROYAL), "scale": (NAVY, DEEP, ROYAL, AZ, SKY), "flank": (DEEP, DEEP, AZ, SKY, CREAM), "skin": (NAVY, COBALT, ROYAL, AZ, AZ2), "band": (AZ2, SKY, CY, ICE, CREAM), "plate": (NAVY, DEEP, ROYAL, AZ, SKY),
          "belly": (AZ2, SKY, ICE, PAPER, CREAM), "root": (DEEP, ROYAL, AZ, SKY, CY), "ice": (AZ2, SKY, CY, ICE, CREAM), "foam": (SKY, CY, CREAM, PAPER, (255, 252, 240)), "horn": (GOLDD, GOLD, GOLDL, SUN, CREAM),
          "gold": (GOLDD, GOLDD, GOLD, GOLDL, SUN), "eye": (GOLD, GOLDL, SUN, (255, 240, 190), CREAM), "iris": ((176, 92, 26), (206, 122, 36), (226, 150, 52), (236, 170, 70), (240, 186, 92)), "ember": ((104, 38, 22), (128, 50, 26), (150, 66, 28), (168, 80, 34), (168, 80, 34)), "pupil": (NAVY, NAVY, (10, 14, 34), NAVY, NAVY), "mouth": ((58, 16, 28), (84, 24, 34), (112, 34, 42), (140, 48, 52), (140, 48, 52)),
          "tongue": ((130, 40, 44), (164, 56, 54), (190, 74, 64), (214, 104, 84), (232, 140, 112)), "tooth": (ICE, PAPER, CREAM, (255, 252, 240), (255, 252, 240))}
D.TEX_W, D.TEX_H = 1024, 1024
D.PALEMATS, D.LIT, D.ORDER, D.NAME = ("foam", "ice", "belly", "tooth", "horn"), ("eye", "iris"), list(D.MATS), "azure_dragon"
SCALED = ("back", "plate")

def swatch(mat, rnd):
    """Clean colour, cut as the old prints cut it: scales in rows, each with its dark line and pale lip; hair and horn in long lines."""
    c = [np.array(v, float) for v in D.MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3)); img[:] = c[2]; yy, xx = np.mgrid[0:S, 0:S]
    if mat == "plate":                                               # one scale, its rear edge to the right: dark where the next lies over it, brightening to a pale lip
        e = S - 1 - xx; img[e < 9] = c[2]; img[e >= 6] = c[2] * 0.4 + c[1] * 0.6; img[e < 4] = c[3]; img[e < 2] = c[3] * 0.35 + c[4] * 0.65; img[(yy % 8 == 0) & (e > 0)] = c[1]; img[(yy % 8 == 4) & (e > 3) & (e < 8)] = c[3]; return img.astype(np.uint8)
    if mat in SCALED:                                                # (they point along +x: the tail)
        P = 8
        for row in range(-1, S // 4 + 2):
            for col in range(S // P + 1, -2, -1):                    # from the tail forward: each lies over the next behind it
                cx, cy = col * P + (row % 2) * P / 2, row * 4 + 2; u = (xx - cx + S / 2) % S - S / 2; v = (yy - cy + S / 2) % S - S / 2; r = np.hypot(u, v * 1.45); m = (r < 6.0) & (u > -3.2)
                img[m] = c[2]; img[m & (u > 0.8)] = c[2] * 0.5 + c[3] * 0.5; img[m & (u > 2.6)] = c[3]; img[m & (r > 5.0) & (u > -0.8)] = c[1]
        return np.clip(img, 0, 255).astype(np.uint8)
    if mat in ("scale", "flank"):                                    # strands of water, a white line on the lit edge of each and a dark one beneath
        ph = rnd.uniform(0, 6.28); k = yy / S * 4 + 0.45 * np.sin(2 * np.pi * xx / S + ph) + 8; b_ = np.floor(k).astype(int); f = k - b_; img = np.array([(DEEP, AZ, ROYAL, AZ2), (AZ, ROYAL, AZ2, COBALT)][mat == "flank"], float)[b_ % 4].copy(); lit = f > 0.8; img[lit] = SKY; img[lit & (b_ % 2 == 0)] = CREAM; img[f < 0.13] = NAVY; return np.clip(img, 0, 255).astype(np.uint8)
    if mat in ("foam", "ice", "root"):
        ph = rnd.uniform(0, 6.28); k = yy + 1.6 * np.sin(2 * np.pi * xx / S + ph); f = np.mod(k, 5); img[f < 1.0] = c[1]; img[(f > 2.6) & (f < 3.6) & (np.sin(2 * np.pi * 2 * xx / S + ph) > -0.2)] = c[3]
    elif mat in ("horn", "gold"):
        img[np.mod(xx + (yy % 3 == 0), 7) == 0] = c[1]; img[np.mod(yy, 9) == 2] = c[3]
    elif mat == "belly": img[np.mod(yy + 1, 11) == 0] = c[1]; img[np.mod(xx, 16) == 0] = c[1]
    elif mat in ("skin", "band"):
        for _ in range(7): x, y = int(rnd.integers(0, S - 8)), int(rnd.integers(0, S)); img[y, x:x + 7] = c[3 if rnd.random() < 0.6 else 1]
    return np.clip(img, 0, 255).astype(np.uint8)
D.swatch = swatch
_faces = D.faces; _texture = D.texture; ATLAS = [None, 0, 512, 0]; FINE = [1.0]                             # (FINE: texels to a unit in what is painted by place)
def texture():
    ATLAS[:] = [_texture(), 0, 512, 0]; return ATLAS[0]
D.texture = texture
BANDS = (ROYAL, AZ2, DEEP, AZ, ROYAL, AZ2, COBALT, AZ)
SWELL = 58.0                                                         # how long one wave of its body is
swell = lambda z: 0.5 + 0.5 * np.sin(2 * np.pi * (z - 40) / SWELL)
def water(z, q, arc):
    """The colour of its hide at `z` down its length and `q` round it (0 the spine, 1 the belly line; `arc` the same in units): strands of
    water running along it, rising into each wave of the comb and drawn out thin behind, a white line on the lit edge of each and a
    dark one under it; scales cut faintly over the back; and foam spilling from the crests."""
    z, q, arc = np.broadcast_arrays(np.asarray(z, float), q, arc); ph = 2 * np.pi * (z - 40) / SWELL
    psi = q * 4.0 + (1.0 - 0.45 * q) * np.sin(ph - 1.5 * q) + 0.30 * np.sin(2.3 * ph + 5 * q) + 30; k = np.floor(psi).astype(int); f = psi - k; img = np.array(BANDS, float)[np.mod(k, len(BANDS))].copy()
    sc = np.mod(z + 3 * (np.floor(arc / 4) % 2), 6); rim = np.abs(sc - 0.6 - 2.6 * np.abs(np.mod(arc, 4) / 4 - 0.5) * 2); img[(rim < 0.6) & (q < 0.62)] *= 0.72                             # scales
    thick = 0.17 + 0.16 * swell(z + 14 * q) * (k % 2 == 0); lit = f > 1 - thick; img[lit] = np.where((k % 3 == 0)[lit][:, None], np.array(CREAM, float), np.array(SKY, float)); img[f < 0.12] = NAVY       # the white line, the dark one under it
    img[lit & (np.sin(z * 0.23 + k * 2.1) < -0.72)] = AZ2                                                                                               # (it breaks here and there)
    n = np.sin(z * 0.61 + arc * 0.9) + np.sin(z * 0.27 - arc * 1.3 + 1) + 0.7 * np.sin(z * 1.1 + arc * 0.5); edge = 0.05 + 0.30 * swell(z) ** 2 + 0.050 * n; foam = q < edge; img[foam] = CREAM; img[foam & (n > 1.1)] = CY; img[(q >= edge) & (q < edge + 0.035)] = SKY      # foam
    return img
def paint(cube, out):
    """Each face of a painted cuboid gets a tile of its own, coloured by where it lies on the beast."""
    kind, data = cube["coat"]; res = []; tex = ATLAS[0]
    for nm, (u, v, w, h), nl in out:
        k = D.SHADES[int(v) % 256 // D.SW]; tw, th = (max(1, int(math.ceil(cube["s"][i_] * FINE[0]))) for i_ in ((2, 1) if nm in ("east", "west") else (0, 2) if nm in ("up", "down") else (0, 1)))
        if ATLAS[1] + tw > 1024: ATLAS[1], ATLAS[2], ATLAS[3] = 0, ATLAS[2] + ATLAS[3], 0
        x0, y0 = ATLAS[1], ATLAS[2]; ATLAS[1] += tw; ATLAS[3] = max(ATLAS[3], th); assert y0 + th <= D.TEX_H, "the dragon's hide does not fit"
        c = np.array(D.CORN[nm], float) * cube["s"] / 2; a = (np.arange(tw) + 0.5)[None, :, None] / tw; b = (np.arange(th) + 0.5)[:, None, None] / th; pos = cube["c"] + (c[0] + (c[1] - c[0]) * a + (c[3] - c[0]) * b) @ cube["F"].T
        loc = (c[0] + (c[1] - c[0]) * a + (c[3] - c[0]) * b) / cube["s"]
        if callable(kind): img = kind(pos, loc, data)
        elif kind == "body": sw_, sh_, yc = data; an = np.arctan2(np.abs(pos[..., 0]) / sw_, (pos[..., 1] - yc) / sh_); q = an / (0.78 * np.pi); img = water(pos[..., 2], q, an * (sw_ + sh_) / 4)
        elif kind == "fin":                                          # the hollow of a wave: strands drawn up along it, and foam eating in from its back as it nears the lip
            f, a_, sd = data; x_, al = np.clip(loc[..., 0] + 0.5, 0, 1), loc[..., 2]; e = np.array([0, .13, .27, .36, .46, .60, .69, .80, .90, 1.1]); cols = np.array([CREAM, AZ, DEEP, AZ2, ROYAL, CY, AZ, DEEP, CREAM], float)
            x_, al = np.broadcast_arrays(x_, al); img = cols[np.clip(np.searchsorted(e, x_ + 0.02 * np.sin(6 * al + 5 * f + sd), side="right") - 1, 0, 8)].copy(); eat = 0.08 + 1.5 * max(0, f - 0.36) + 0.10 * np.sin(al * 9 + sd + 7 * f); img[x_ < eat + 0.10] = CY; img[x_ < eat] = CREAM
        else: an = np.clip((data(pos[..., 2]) - pos[..., 1]) / 13.0, 0, 1); img = water(pos[..., 2] * 1.0 - 6, 0.34 + 0.6 * an, np.abs(pos[..., 0]) + 13 * an)
        lum = img.mean(-1, keepdims=True); kk = np.where(lum > 150, 1 - (1 - k) * 0.35, k); tex[y0:y0 + th, x0:x0 + tw, :3] = np.clip(img * kk ** np.array([1.15, 1.0, 0.8]), 0, 255); tex[y0:y0 + th, x0:x0 + tw, 3] = 255; res.append((nm, (x0, y0, tw, th), nl))
    return res
def painted(b, first, coat):
    for c in BONES[b]["cubes"][first:]: c["coat"] = coat
def faces(cube, Rb, n):
    """Scales point to the tail on every side of the body: the faces the game lays the other way round are turned."""
    out = _faces(cube, Rb, n)
    if "coat" in cube: return paint(cube, out)
    if cube["mat"] not in SCALED: return out
    c, s = cube["c"], cube["s"]; col = D.ORDER.index(cube["mat"]) * D.SW; res = []      # and laid by where they are, not by chance: the rows run on from plate to plate
    for nm, (u, v, w, h), nl in out:
        if cube["mat"] == "plate": lv = v // D.SW * D.SW; w, h = min(w, 16), min(h, 16); res.append((nm, (col + 32, lv, -w, h) if nm == "west" else (col, lv + 32, w, -h) if nm == "up" else (col, lv + 32 - h, w, h) if nm == "down" else (col + 32 - w, lv, w, h), nl)); continue
        lv = v // D.SW * D.SW; along = int(c[2] - s[2] / 2) % 8; across = int(c[0] - w / 2) % 8 if nm in ("up", "down") else int(-c[1] - h / 2) % 8; w, h = min(w, 24), min(h, 24)
        u, v = (col + across, lv + along) if nm in ("up", "down") else (col + along, lv + across)
        res.append((nm, (u + w, v, -w, h) if nm == "west" else (u, v + h, w, -h) if nm == "up" else (u, v, w, h), nl))
    return res
D.faces = faces

body_r = D.prof([0, .05, .15, .26, .45, .62, .8, .92, 1], [6.6, 7.6, 11.2, 11.0, 10.2, 10.6, 8.2, 5.2, 2.6])
V_ = lambda *v: np.array(v, float)
HAIR = ("root", "root", "ice", "foam", "foam", "foam")
extra = {}                                                           # what the joints of its own do (Molang)
T = "query.life_time"
sway = lambda rate, ph, amp, off=0: f"{off} + math.sin({T} * {rate} - {ph:.0f}) * {amp:.2f}" if off else f"math.sin({T} * {rate} - {ph:.0f}) * {amp:.2f}"

def lock(nm, parent, root, d, wide, L, w, t, curl, joints=3, n=9, mats=HAIR, phase=0.0, amp=7.0, bend=0.0, sg=1):
    """A lock of hair with joints: `n` flat pieces, broad in the middle and drawn out to a point, turning `curl` degrees over its length."""
    d = unit(d); wide = np.asarray(wide, float); wide = unit(wide - (wide @ d) * d); p = np.asarray(root, float); out = []
    for k in range(n):
        f = k / (n - 1); a = math.radians(curl / n * (0.4 + 1.2 * f)); d, wide = unit(d * math.cos(a) + wide * math.sin(a)), unit(wide * math.cos(a) - d * math.sin(a)); ax = np.cross(d, wide); e = math.radians(bend / n); d = unit(d * math.cos(e) + ax * math.sin(e))
        if k % (n // joints) == 0 and k // (n // joints) < joints:
            j = k // (n // joints); parent = bone(f"{nm}_{j}", parent, X(sg, p)); extra[parent] = {"rotation": [sway(210, phase + 55 * j, amp * (0.5 + 0.35 * j)), sway(170, phase * 1.3 + 60 * j + 40, amp * (0.6 + 0.4 * j) * sg), 0]}
        l = L / n; g = (0.55 + 1.05 * f) if f < 0.4 else (0.97 * (1 - (f - 0.4) / 0.6) ** 0.75 + 0.10); m = mats[min(len(mats) - 1, int(f * len(mats)))]
        box(parent, p + d * l * 0.5, (w * g, t * (1 - 0.6 * f), l * 1.34), frame_of(d, wide), m, sg); p = p + d * l
    return p

def head():
    H = bone("head", "dragon", (0, 0, 4)); J = bone("jaw", H, (0, -3.5, -2), (16, 0, 0)); B = lambda b, c, s, m, F=I3, sg=1: box(b, c, s, F, m, sg)
    zs = [8, 4, 0, -4, -8, -12, -16, -20, -24, -28, -32, -35]; ip = lambda z, v: float(np.interp(-z, [-q for q in zs], v))
    Wd = (10, 12.6, 14.4, 14.8, 13.4, 10.8, 9.0, 8.4, 9.0, 10.6, 10.0, 6.2); Tp = (7.0, 8.8, 9.8, 9.4, 7.6, 5.2, 4.0, 3.6, 3.9, 5.0, 5.2, 3.4); Bt = (-5, -4.2, -3.4, -3.0, -3.0, -3.0, -3.0, -3.0, -3.2, -3.6, -3.8, -2.6)
    for k in range(17):                                              # skull and muzzle, slice by slice: a high round brow, a dip, and the broad nose lifting again
        z = 7.0 - 2.6 * k; w, t, u = ip(z, Wd), ip(z, Tp), ip(z, Bt); h = t - u; a = math.degrees(math.atan2(ip(z + 1.3, Tp) - ip(z - 1.3, Tp), 2.6))
        B(H, (0, u + h * 0.34, z), (w, h * 0.62, 3.2), "flank" if k > 5 else "scale"); B(H, (0, u + h * 0.48, z), (w * 0.84, h * 0.90, 3.2), "scale", pitch(a * 0.4)); B(H, (0, t - 0.8, z), (w * 0.56, 1.8, 3.6), "back", pitch(a))
        if k > 4: [B(H, (w * 0.47, u + 0.5, z), (1.3, 1.5, 3.1), "band", yaw(math.degrees(math.atan2(ip(z + 1.3, Wd) - ip(z - 1.3, Wd), 5.2))), sg) for sg in (1, -1)]      # the pale lip
        if 5 < k < 13: B(H, (0, t + 0.5, z), (2.6 - 0.1 * k, 1.5, 2.9), "gold" if k % 2 else "horn", pitch(a + 10))
    for c in BONES[H]["cubes"]:
        if c["mat"] in ("flank", "scale", "back"):
            if -25 < c["c"][2] < -9: c["mat"] = "back" if c["mat"] == "back" else "skin"      # (plain dark skin before the eye: nothing there to draw the look from it)
            else: c["coat"] = ("head", lambda z: np.interp(-z, [-q for q in zs], Tp) + 1)
    B(H, (0, -3.0, -20), (8.0, 1.2, 27), "mouth")
    def side(sg, n):
        b = lambda c, s, m, F=I3, bb=H: box(bb, c, s, F, m, sg)
        # the eye of a thing that has never looked up at anyone: long and narrow, its inner corner low, its outer drawn up and back; turned to the front, sunk under a brow like a
        # cliff that cuts the top off it. Amber, burning brighter toward a slit; ink all round it, run out behind in one stroke.
        E = yaw(27) @ pitch(17); O = V_(6.9, 4.6, -8.8); e = lambda x, y, z, s, m, F=I3: b(O + E @ V_(x, y, z), s, m, E @ F)
        e(-0.6, -0.2, 0.2, (3.0, 5.4, 11.6), "pupil"); e(-0.2, 0.9, 7.0, (2.2, 2.4, 5.0), "pupil", pitch(12)); e(-0.5, 1.9, 10.8, (1.7, 1.3, 4.4), "pupil", pitch(20)); e(-0.4, -1.3, -6.2, (2.2, 1.8, 3.4), "pupil", pitch(10))
        for k in range(11):                                          # (cut in upright slices, so that its outline is a blade's and its light runs in to the slit)
            z = -4.7 + 0.94 * k; u = z / 5.2; d = abs(z + 0.5); top = 1.55 * (1 - abs(u) ** 3.0) + 0.10; bot = -1.95 * (1 - abs(u + 0.12) ** 2.0)
            e(0.75 + 0.34 * (1 - u * u), (top + bot) / 2, z, (1.3, max(0.7, top - bot), 0.98), "ember")
            if d < 2.6: h = 2.15 * math.sqrt(1 - (d / 2.75) ** 2); t_ = min(top + 0.1, h - 0.25); e(1.05, (t_ - h - 0.25) / 2, z, (1.3, t_ + h + 0.25, 0.98), "iris")
        for w_, h_ in ((1.5, 2.9), (2.7, 1.9)): e(1.25, -0.3, -0.5, (1.3, h_, w_), "eye")
        e(1.5, -0.25, -0.5, (1.3, 3.7, 0.72), "pupil"); e(1.7, 0.85, -1.5, (1.2, 0.6, 0.6), "tooth")
        # the brow: three heavy plates stepping back and up, an edge of gold along the lowest; under the eye a hard lid
        e(0.7, 2.75, -2.6, (4.4, 2.5, 8.6), "back", pitch(5) @ roll(-14)); e(0.3, 3.9, 2.4, (4.6, 2.8, 9.0), "back", pitch(13) @ roll(-14)); e(-0.6, 5.0, 0.6, (4.4, 2.2, 10.0), "skin", pitch(10) @ roll(-20)); e(0.4, 2.7, -7.6, (3.4, 2.2, 3.4), "skin", pitch(-16) @ roll(-10))
        e(1.75, 1.75, -1.4, (2.0, 0.75, 10.2), "gold", pitch(4)); e(1.35, 2.75, 5.8, (2.0, 0.75, 5.6), "gold", pitch(16))
        e(0.5, -2.75, 0.4, (2.6, 1.3, 9.4), "skin", pitch(5) @ roll(12)); e(-0.1, -3.9, 1.0, (2.4, 1.6, 8.0), "scale", pitch(8) @ roll(16))
        for j, (y, z, L, up) in enumerate(((10.2, -6.0, 15, 0.40), (9.6, -2.6, 15, 0.26), (7.4, 0.2, 13, 0.10))): lock(f"brow{n}{j}", H, (7.2 + 0.3 * j, y, z), (0.55, up, 0.8), (0, 1, -0.4), L, 3.6, 2.0, 40, 1, 6, ("ice", "foam", "foam"), 40 * j, 4, 0, sg)
        # nose: a round wing to either nostril, curling over
        b((3.6, 4.0, -33.2), (4.2, 4.2, 5.2), "flank", yaw(14)); b((3.8, 5.6, -31.8), (3.4, 2.2, 5.0), "skin", yaw(14) @ pitch(-10)); b((4.0, 3.6, -36.0), (2.2, 2.0, 1.0), "pupil"); b((3.7, 5.2, -35.8), (3.4, 1.1, 1.4), "band", roll(-16))
        b((6.6, 0.8, -3), (3.0, 7.2, 9.0), "flank", yaw(10)); b((7.6, 0.4, 1.4), (2.2, 6.0, 6.0), "scale", yaw(20))
        for z, L, w in ((-33.0, 6.8, 2.5), (-29.4, 3.0, 1.8), (-26.0, 2.7, 1.7), (-22.6, 2.5, 1.7), (-19.2, 4.4, 2.1), (-15.6, 2.4, 1.6), (-12.4, 2.0, 1.5)): chain(H, (ip(z, Wd) * 0.42, -3.0, z), (0.05, -1, 0.14), (1, 0, 0), (w, w * 0.68, w * 0.34), (w, w * 0.68, w * 0.34), (L * 0.42,) * 3, 0, -9, "tooth", 0.12, sg)
        # the lower jaw
        for k in range(9):
            z = -1.0 - 3.4 * k; w = ip(z, Wd) * 0.80; box(J, (w * 0.40, -6.2 + 0.08 * k, z), (2.6, 4.6 - 0.16 * k, 3.9), I3, "scale", sg); box(J, (w * 0.46, -4.6, z), (1.2, 1.2, 3.8), I3, "band", sg)
        for z, L, w in ((-30.2, 6.0, 2.2), (-26.6, 2.6, 1.6), (-23.2, 2.4, 1.6), (-19.8, 3.4, 1.8), (-16.4, 2.2, 1.5), (-13.0, 1.9, 1.4)): chain(J, (ip(z, Wd) * 0.34, -4.4, z), (0.06, 1, 0.12), (1, 0, 0), (w, w * 0.68, w * 0.34), (w, w * 0.68, w * 0.34), (L * 0.42,) * 3, 0, 9, "tooth", 0.12, sg)
        # antlers: a stag's, gold at the burr and pale at the tines
        A = bone(f"horn{n}", H, X(sg, (4.4, 9, 2))); am = ("gold", "gold", "horn", "horn", "horn", "horn", "foam", "foam"); b((4.6, 9.6, 1.8), (5.6, 3.0, 5.6), "gold", pitch(24), A)
        rod(A, [(4.4, 8.4, 1), (6.6, 15, 6), (10.0, 20, 15), (13.6, 24.6, 25), (13.0, 32, 34), (10.4, 40, 40)], 12, (4.4, 1.1), (4.4, 1.1), (1, 0, 0), am, 0.32, sg)
        rod(A, [(6.8, 15.5, 7), (7.6, 22, 5.6), (8.8, 28, 9.4), (8.2, 33, 14)], 7, (3.0, 0.9), (3.0, 0.9), (1, 0, 0), ("horn", "horn", "horn", "foam"), 0.32, sg)
        rod(A, [(11, 21.6, 18), (16, 25.4, 20.6), (20, 31.4, 26), (20.6, 37.6, 32)], 7, (2.8, 0.9), (2.8, 0.9), (1, 0, 0), ("horn", "horn", "horn", "foam"), 0.32, sg)
        rod(A, [(13.6, 26, 27), (17.4, 27.4, 34), (18.6, 31.8, 41)], 5, (2.4, 0.8), (2.4, 0.8), (1, 0, 0), ("horn", "horn", "foam"), 0.32, sg)
        e = bone(f"ear{n}", H, X(sg, (7.4, 5.4, 3))); chain(e, (7.4, 5.6, 2.4), (0.72, 0.22, 0.72), (0, 1, 0), (4.2, 5.4, 5.0, 3.6, 1.8), (2.4, 2.0, 1.6, 1.2, 0.8), (4, 4.2, 4, 3.8, 3.6), 5, 4, ("scale", "skin", "ice", "foam", "foam"), sg=sg); chain(e, (8.2, 5.8, 3.0), (0.72, 0.22, 0.72), (0, 1, 0), (2.0, 2.8, 2.4), (2.6, 2.2, 1.8), (4, 4, 3.8), 5, 4, "gold", sg=sg)
        # whiskers: from beside the nose, out, and away behind it in one long line; four joints
        path = [(5.0, 0.6, -31), (10.5, 1.8, -34), (16.6, 0.2, -29), (20.0, -4.6, -18), (23.0, -5.4, -4), (28.0, -1.8, 9), (31.0, 0.4, 24), (30.6, -3.6, 38)]; P = spline(path, 17); par = H
        for k in range(4):
            q = bone(f"whisker{n}{k}", par, X(sg, P[4 * k])); rod(q, path, 16, (2.3, 0.8), (2.0, 0.8), (0, 1, 0), ("ice", "foam", "foam"), 0.36, sg, 4 * k, 4 * k + 4); par = q
            extra[q] = {"rotation": [sway(150, 62 * k, 5 + 2.6 * k), sway(125, 70 * k + 30, (4 + 2.4 * k) * sg), 0]}
        # the mane: long locks from behind the jaw, the cheek and the crown, streaming down the neck
        for j, (y, z, dy, L, cu) in enumerate(((-4.4, 3, -0.42, 26, 46), (-0.8, 5, -0.10, 34, 34), (3.2, 6, 0.16, 38, -22), (7.0, 6, 0.40, 36, -34))): lock(f"mane{n}{j}", H, (6.6 - 0.9 * max(0, j - 1), y, z), (0.52 - 0.09 * j, dy, 0.86), (0, 1, 0), L * 1.35, 7.0, 2.6, cu, 3, 12, HAIR, 45 * j + 20 * (sg > 0), 6, 0, sg)
        for j, z in enumerate((-4, -9, -14)): lock(f"beard{n}{j}", J, (4.8 - 0.4 * j, -8.0, z), (0.34, -0.62, 0.72), (0, -1, 0.4), 15 - 2.4 * j, 3.8, 1.9, -36, 2, 6, ("root", "ice", "foam", "foam"), 50 * j, 6, 0, sg)
    sides2(side)
    for k in range(9): z = -1.0 - 3.4 * k; box(J, (0, -7.8 + 0.12 * k, z), (ip(z, Wd) * 0.62, 1.8, 3.8), I3, "belly"); box(J, (0, -5.6, z), (ip(z, Wd) * 0.6, 1.4, 3.8), I3, "mouth")
    box(J, (0, -5.6, -31.4), (6.0, 4.0, 3.0), I3, "flank"); box(J, (0, -7.0, -31.0), (4.0, 2.4, 3.4), I3, "belly")
    chain(J, (0, -4.6, -5), (0, 0.05, -1), (1, 0, 0), (4.2, 4.4, 4.0, 3.2, 1.8), (1.5, 1.4, 1.2, 1.0, 0.8), (6, 6, 5.4, 4.6, 3.8), 0, -7, "tongue")
    lock("goatee", J, (0, -7.6, -29.5), (0, -0.86, 0.36), (1, 0, 0), 25, 5.0, 2.6, 0, 3, 9, ("root", "ice", "foam", "foam"), 0, 7, 46)
    for j, (y, z, L) in enumerate(((9.6, 4, 40), (8.4, 8, 34))): lock(f"nape{j}", H, (0, y, z), (0, 0.50 - 0.2 * j, 0.86), (1, 0, 0), L * 1.3, 7.0, 2.8, 0, 3, 12, HAIR, 70 * j, 5, -34)

def assemble():
    BONES.clear(); extra.clear(); bone("dragon", None, (0, 0, 0)); head(); parent = "dragon"
    for i in range(SEGS):
        z = Z0 + i * SEG; zc = z + SEG / 2; s = (i + 0.5) / SEGS; R = float(body_r(s)); w, h = 1.62 * R, 1.72 * R; b = bone(f"body{i}", parent, (0, 0, z), (round(D.REST[i], 2), round(D.REST_Y[i], 2), 0)); parent = b; L = SEG + 1.8
        dw = 1 - float(body_r(min(1, s + 1 / SEGS))) / R                        # (each ring is a shade broader behind than the next begins: they lap like armour)
        box(b, (0, 0, z), (w * 0.80, h * 0.80, SEG * 0.9), I3, "skin")                                           # the joint: a round block both rings run over
        n0 = len(BONES[b]["cubes"])
        for fw, fh in ((1.0, 0.36), (0.95, 0.56), (0.85, 0.74), (0.70, 0.88), (0.50, 0.98), (0.26, 1.03)): box(b, (0, h * 0.03, zc), (w * fw, h * fh, L), I3, "scale")
        painted(b, n0, ("body", (w, h, h * 0.03)))
        for sg in (1, -1):                                          # a broken line of foam where the water meets the pale belly
            for q in range(2): g = 1.5 + 1.3 * swell(z + 4.5 * q) + 0.6 * ((i * 3 + q) % 2); box(b, (w * 0.375, -h * 0.335, z + SEG * (0.25 + 0.5 * q)), (1.7, g, SEG * 0.56), roll(-34), "foam" if (i + q) % 3 else "ice", sg)
        for q in range(2): box(b, (0, -h * 0.455 - 0.2, z + SEG * (0.27 + 0.5 * q)), (w * 0.66, 2.4, SEG * 0.56), pitch(-10), "belly"); box(b, (0, -h * 0.40, z + SEG * (0.27 + 0.5 * q)), (w * 0.74, 1.8, SEG * 0.5), I3, "ice")      # broad pale scutes, two to a ring
        comb(i, b, z, w, h, R)
        if i in (6, 21): sides2(lambda sg, n, i=i: leg(sg, n, "F" if i == 6 else "H", b, w, h, zc))
    zt = Z0 + SEGS * SEG - 2; box(parent, (0, 0, zt), (4.4, 4.6, 7), I3, "scale")
    for k, (d, wd, L, cu) in enumerate((((0, 0.05, 1), (0, 1, 0), 76, 40), ((0, 0.42, 0.9), (0, 1, 0), 44, 52), ((0, -0.36, 0.93), (0, -1, 0), 42, 48), ((0.40, 0.12, 0.9), (1, 0, 0), 40, 40), ((-0.40, 0.12, 0.9), (-1, 0, 0), 40, 40), ((0.22, -0.2, 0.95), (1, 0, 0), 28, 55), ((-0.22, 0.3, 0.95), (-1, 0, 0), 28, 55))): lock(f"tail{k}", parent, (0, 0, zt), d, wd, L, 9.0 if k == 0 else 7.0, 3.0, cu, 3, 9, HAIR, 40 * k, 7)
    return BONES

def comb(i, b, z, w, h, R):
    """The comb down its back is the sea itself: low water between, heaping up ring by ring to a great crest that rears, hooks over and breaks, foam along its lip and thrown off it."""
    c = bone(f"crest{i}", b, (0, h * 0.46, z + 2)); a = float(swell(z)); peak = a >= float(swell(z - SEG)) and a > float(swell(z + SEG)); k = (0.62 + 0.55 * R / 11) * min(1, 0.34 + i * 0.095) * min(1, (SEGS - i) / 5 + 0.35); g = k * (0.55 + 0.95 * a ** 2.2) * (1.16 if peak else 1)
    n = 8 if a > 0.6 else 6; W = np.interp(np.linspace(0, 1, n), [0, 0.3, 0.6, 0.85, 1], [11.0, 9.6, 6.8, 4.4, 1.5]) * g; ln = np.interp(np.linspace(0, 1, n), [0, 1], [5.6, 3.6]) * g; cu = 15 + 9 * a; d, wd, p = unit((0, 0.66, 0.75)), unit((0, 0.75, -0.66)), np.array([0, h * 0.42, z + 0.5])
    for j in range(n):
        f = j / (n - 1); 
        if j: r = math.radians(cu * (0.4 + 1.1 * f)); d, wd = unit(d * math.cos(r) + wd * math.sin(r)), unit(wd * math.cos(r) - d * math.sin(r))
        F = frame_of(d, wd); m = p + d * ln[j] / 2; t = (3.6 - 1.7 * f) * (0.8 + 0.35 * a); q0 = len(BONES[c]["cubes"])
        box(c, m, (W[j], t, ln[j] * 1.36), F, "foam" if f > 0.7 else "scale"); painted(c, q0, ("fin", (f, a, i * 2.1)))
        if f > 0.5 and a > 0.35: box(c, m - F @ [W[j] * 0.30, 0, 0], (W[j] * 0.66, t * 1.9, ln[j] * 0.9), F, "foam"); box(c, m + F @ [W[j] * 0.40, 0, ln[j] * 0.1], (W[j] * 0.34, t * 1.5, ln[j] * 0.7), F, "ice")      # the lip, heavy with foam
        elif j == 0: box(c, m - d * ln[j] * 0.3, (W[j] * 0.8, t * 1.7, ln[j]), F, "ice")
        p = p + d * ln[j]
    if peak:                                                         # it breaks: foam runs down either flank, and flies
        for sg in (1, -1): lock(f"spill{'L' if sg > 0 else 'R'}{i}", b, (w * 0.16, h * 0.46, z + 3), (0.72, -0.10, 0.70), (0, -0.7, 0.7), 17 * k, 7.6 * k, 2.6, 80, 1, 6, HAIR[1:], 20 * i, 6, 0, sg)
        for j in range(5): e = bone(f"drop{i}_{j}", c, p + [(j % 3 - 1) * 3.4, 1.5 + 2.6 * (j % 2), 2 + 3.4 * j]); q = (2.6 - 0.35 * j) * k; box(e, BONES[e]["pivot"], (q, q, q), pitch(20 + 30 * j), "foam" if j % 2 == 0 else "ice"); extra[e] = {"position": [0, sway(190, 60 * j + 9 * i, 1.4), sway(140, 80 * j, 1.8)]}

def leg(sg, n, fh, b, w, h, zc):
    """A short strong leg: the shoulder's round mass, elbow, wrist, and an eagle's foot - three toes before and one behind, each with a knuckle and a long hooked claw."""
    F = fh == "F"; nm = fh + n; k = 1.12 if F else 1.2; Hp = np.array([w * 0.44, -h * 0.10, zc]); Kn = Hp + np.array([5.0, -10.0, 9.5]) * k; A = Kn + np.array([2.0, -12.0, -7.0]) * k; ph = (0 if F else 100) + (0 if sg > 0 else 75)
    for r, a_, m in ((0, 7.0, "flank"), (45, 6.3, "scale"), (22, 8.8, "scale"), (67, 8.1, "flank")): g = 13.2 if a_ < 7.5 else 10.6; box(b, (w * 0.46 + 0.6, -h * 0.04, zc + 0.6), (a_, g, g), pitch(r), m, sg)
    l = bone(f"leg{nm}", b, X(sg, Hp)); Ft = frame_of(Kn - Hp, (1, 0, 0)); ln = np.linalg.norm(Kn - Hp); mid = (Hp + Kn) / 2
    for a_, b_, m in ((1.0, 0.62, "scale"), (0.80, 0.86, "flank"), (0.56, 1.0, "scale")): box(l, mid, (9.4 * k * a_, 11.2 * k * b_, ln + 5), Ft, m, sg)
    s = bone(f"shin{nm}", l, X(sg, Kn)); Fs = frame_of(A - Kn, (1, 0, 0)); sl = np.linalg.norm(A - Kn)
    for r in (0, 45): box(s, Kn, ((7.4 - r / 60) * k, 6.6 * k, 6.6 * k), Ft @ pitch(r), "scale", sg)                    # the elbow: round, so that nothing opens as it bends
    for f in (0.28, 0.55, 0.82): q = 1.18 - 0.42 * f; [box(s, Kn + (A - Kn) * f, (6.2 * k * q * a_, 6.8 * k * q * b_, sl * 0.42), Fs, m, sg) for a_, b_, m in ((1, 0.66, "flank"), (0.7, 1, "scale"))]
    for f in (0.3, 0.55, 0.8): box(s, Kn + (A - Kn) * f + Fs @ [0, 3.3 * k * (1.16 - 0.42 * f), 0], (4.0 * k, 1.3, sl * 0.26), Fs @ pitch(8), "belly", sg)
    for j, (d, L) in enumerate((((0.30, 0.50, 0.82), 25), ((0.42, 0.16, 0.90), 21), ((0.30, -0.22, 0.93), 17))): lock(f"wisp{nm}{j}", s, Kn + [0.8, 1.6 - 2 * j, 1.8], d, (0, 1, 0), L, 5.4, 2.2, 40 - 26 * j, 2, 8, HAIR, 60 * j + ph, 8, 0, sg)      # foam streaming from the elbow
    f = bone(f"foot{nm}", s, X(sg, A)); [box(f, A, ((5.8 - r / 60) * k, 5.2 * k, 5.2 * k), pitch(r), "scale", sg) for r in (0, 45)]; box(f, A + [0, -1.8, -3.4], (8.4 * k, 4.2, 7.0), pitch(-10), "scale", sg); box(f, A + [0, -0.2, -3.0], (5.4 * k, 3.0, 6.6), pitch(-14), "flank", sg); box(f, A + [0, -3.6, -3.0], (6.6 * k, 1.6, 6.6), pitch(-8), "belly", sg)
    for j, (dx, fan, back) in enumerate(((-3.2, -0.34, 0), (0, 0.02, 0), (3.2, 0.38, 0), (0.6, 0.12, 1))):
        d = unit((fan, -0.10, 1.0 if back else -1.0)); r0 = A + [dx * k * (0.9 if not back else 1), -2.2, 1.6 if back else -6.2]; q = bone(f"toe{nm}{j}", f, X(sg, r0)); L = (6.4 if j == 1 else 5.6) * (0.72 if back else 1) * k
        chain(q, r0, d + [0, 0.16, 0], (1, 0, 0), (3.6, 3.2), (3.6, 3.2), (L * 0.7, L * 0.6), 0, 0, ("scale", "flank"), 0.2, sg); p1 = r0 + unit(d + [0, 0.16, 0]) * L * 1.06; c = bone(f"claw{nm}{j}", q, X(sg, p1))
        for r in (0, 45): box(c, p1, (3.5 - r / 80, 3.2, 3.2), frame_of(d, (1, 0, 0)) @ pitch(r), "gold", sg)
        chain(c, p1, d + [0, -0.12, 0], (1, 0, 0), (2.7, 2.3, 1.7, 1.0), (2.9, 2.5, 1.8, 1.0), (3.6, 3.4, 3.2, 2.8), 0, 20 if not back else -20, ("horn", "horn", "foam", "foam"), 0.24, sg)
        extra[q] = {"rotation": [sway(130, ph + 96, -9 if back else 9), 0, 0]}; extra[c] = {"rotation": [sway(130, ph + 122, -12 if back else 12), 0, 0]}
    if nm == "FL":                                                   # the pearl, held lightly in the near forefoot, and the breath of light about it
        O = A + [0.4, -8.6, -6.4]; p = bone("pearl", f, X(sg, O))
        for a_, b_, c_ in ((8.0, 4.2, 4.2), (4.2, 8.0, 4.2), (4.2, 4.2, 8.0), (7.2, 5.6, 4.0), (4.0, 7.2, 5.6), (5.6, 4.0, 7.2), (5.6, 7.2, 4.0), (4.0, 5.6, 7.2), (7.2, 4.0, 5.6), (6.0, 6.0, 6.0)): box(p, O, (a_, b_, c_), I3, "eye", sg)
        box(p, O + [1.6, 1.9, -1.6], (2.6, 2.6, 2.6), I3, "tooth", sg)
        for j in range(5): t = j * 1.257; lock(f"flare{j}", p, O + V_(math.cos(t), math.sin(t), 0) * 4.4, (math.cos(t) * 0.75, math.sin(t) * 0.75 + 0.3, 0.8), (-math.sin(t), math.cos(t), 0), 13, 3.0, 1.6, 34, 1, 6, ("horn", "eye", "foam"), 70 * j, 9, 0, sg)
    # it treads the air as it swims: the shoulder leads, elbow, wrist and toes follow one after the other
    extra[l] = {"rotation": [sway(130, ph, 17, -10 if F else 8), 0, sway(130, ph + 40, 5 * sg)]}; extra[s] = {"rotation": [sway(130, ph + 42, 20, 6), 0, 0]}; extra[f] = {"rotation": [sway(130, ph + 78, 18, 8), 0, 0]}
D.assemble = assemble
_anim = D.animation
def animation():
    a = _anim(); bs = a["animations"]["animation.bw.azure_dragon.swim"]["bones"]
    for n in [n for n in bs if n not in BONES]: del bs[n]
    bs.update(extra); return a
D.animation = animation

def preview(path):
    tex, _, _ = D.build(); pose = {"jaw": (6, 0, 0)}
    import re
    for n, r in ((n, r) for n, r in extra.items() if "rotation" in r): pose[n] = tuple(float(eval(str(v).replace(T, "0.7").replace("math.sin", "sind"), {"sind": lambda x: math.sin(math.radians(x))})) for v in r["rotation"])
    for i in range(SEGS): pose[f"body{i}"] = (10 * math.sin(i * 0.42 + 1.5) * min(1, i / 8) - (1.0 if i < 5 else -0.9), 13 * math.sin(i * 0.36 + 0.6) * min(1, i / 6), 0)
    V, UV, Q = D.posed(pose); c = (V.min(0) + V.max(0)) / 2; out = Image.new("RGB", (1800, 1700)); K = {"head"}
    for _ in range(5): K |= {n for n, b in BONES.items() if b["parent"] in K}
    K |= {f"body{i}" for i in range(4)} | {f"crest{i}" for i in range(4)}; Vh, Uh, Qh = D.posed(pose, lambda n: n in K); ch = np.array([0, 4, -8.0]); B = {n for n in BONES if n in ("body5", "body6", "body7", "body8", "crest5", "crest6", "crest7", "crest8")}
    for _ in range(5): B |= {n for n, b in BONES.items() if b["parent"] in B and not n.startswith("body")}
    Vb, Ub, Qb = D.posed(pose, lambda n: n in B); cb = (Vb.min(0) + Vb.max(0)) / 2
    for at, sz, v, y, p, sc in (((0, 0), (1800, 560), (V, UV, Q, c), 90, 8, 3.9), ((0, 560), (900, 560), (V, UV, Q, c), 140, 22, 2.7), ((900, 560), (900, 560), (Vb, Ub, Qb, cb), 128, 6, 8), ((0, 1120), (900, 580), (Vh, Uh, Qh, ch), 96, 6, 9), ((900, 1120), (900, 580), (Vh, Uh, Qh, ch), 152, 14, 9)):
        out.paste(D.render(*v[:3], tex, y, p, sc, sz, v[3], ss=1), at)
    out.save(path); print(V.min(0), V.max(0))

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--write": print("azure_dragon", D.write(sys.argv[2])); sys.exit(0)
    preview(sys.argv[1]); print(D.build.cubes, "cubes,", len(BONES), "bones")
