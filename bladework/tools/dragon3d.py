"""The water dragon of the Tide Spear's art: a Minecraft-style model, built from about a thousand small cuboids.

Chunky on purpose, with real depth: a long body of 30 jointed segments, each a core with armour laid over it in layers
(a shingled back plate with a keel, shoulder and flank plates standing proud of the hide, a strip of foam along the
flank, belly plates with glowing seams); a head of stacked blocks (brow ridges overhanging lit eyes, a stepped snout,
a hinged jaw with teeth and a glowing tongue); antlers, a crown of spikes of foam, whiskers; fins of foam down the
whole back, spray off the flanks; four clawed legs; a fan for a tail. Blockbench opens the geometry file as it is.

The texture is pixel art at Minecraft's own density (one texel to a model unit, 16 to the block): a swatch of scales
for every material at five brightnesses. Each face of each cuboid takes the swatch that suits the way it faces, so the
model carries its own light and shade and can be drawn at full brightness, by day or night.

Model space: 16 units to the block; the dragon faces north (-z): the head is at the origin, the body trails to +z.

    python3 tools/dragon3d.py out.png      # a preview: the model posed mid-swim, rendered from four sides
"""
import json, math, os, sys
import numpy as np
from PIL import Image
from rig import _rot, _mat, flip

# deep, as the water cut is drawn (elemfx.stroke_azure_tide): navy, royal blue, cyan kept for lines and the lit band
INK, NAVY, COBALT, ROYAL, AZ, AZ2, CY, SKYC, LCY, ICE, ICE2, PERI, WHITE = ((13, 20, 44), (17, 34, 76), (20, 44, 92), (27, 67, 126), (32, 82, 146), (47, 103, 163), (124, 178, 206),
                                                                           (157, 197, 212), (190, 216, 218), (212, 222, 214), (230, 230, 218), (146, 176, 192), (246, 240, 222))
MOUTH, GUM = (17, 34, 76), (27, 67, 126)
# material: (darkest, dark, base, light, highlight) - the colours of the author's own picture of the dragon: a body of
# azure with a broad band of bright cyan along it, royal blue only low down and on the armour, and foam of pure white,
# ice blue in its shade
MATS = {"dark": (COBALT, COBALT, ROYAL, AZ, AZ2), "deep": (NAVY, NAVY, NAVY, COBALT, ROYAL), "mid": (COBALT, COBALT, ROYAL, AZ, CY), "light": (ROYAL, ROYAL, AZ, AZ2, CY),
        "band": (AZ, AZ2, AZ2, CY, LCY), "belly": (SKYC, LCY, ICE, ICE2, WHITE), "foam": (PERI, ICE, WHITE, WHITE, WHITE), "ice": (PERI, ICE, ICE2, WHITE, WHITE),
        "wet": (ROYAL, AZ, AZ2, CY, LCY), "horn": (SKYC, LCY, ICE2, WHITE, WHITE), "glow": (LCY, ICE2, WHITE, WHITE, WHITE), "seam": (CY, (64, 204, 255), (111, 224, 255), (216, 248, 255), WHITE),
        "tooth": (ICE, ICE2, WHITE, WHITE, WHITE), "mouth": (INK, INK, MOUTH, GUM, GUM), "pupil": (NAVY, NAVY, COBALT, COBALT, ROYAL)}
PALEMATS = ("foam", "ice", "horn", "tooth", "belly"); LIT = ("glow", "seam", "band")
ORDER = list(MATS); SW = 32; SHADES = (1.0, 0.9, 0.8, 0.7, 0.6); TEX_W, TEX_H = 512, 512
LIGHT = np.array([0.0, 1.0, -0.35]) / math.hypot(1, 0.35)
PALE_K, PALE_EXP = 0.2, (1.7, 1.1, 0.35)                # how far pale materials darken in shade, and towards which colour
SEGS, Z0, SEG = int(os.environ.get("BW_DRAGON_SEGS", 30)), 4.0, 9.0           # (the Azure Dragon is the same beast, longer)
NAME = "water_dragon"
LEN = SEGS * SEG

def unit(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v) or 1.0)
def prof(xs, ys):
    xs = np.asarray(xs, float); ys = np.asarray(ys, float); m = np.gradient(ys, xs)
    def f(t):
        t = np.clip(np.asarray(t, float), xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, t, side="right") - 1, 0, len(xs) - 2)
        h = xs[i + 1] - xs[i]; s = (t - xs[i]) / h
        return (2 * s**3 - 3 * s**2 + 1) * ys[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (-2 * s**3 + 3 * s**2) * ys[i + 1] + (s**3 - s**2) * h * m[i + 1]
    return f
def spline(pts, n):
    pts = np.asarray(pts, float); K = len(pts); out = []
    for t in np.linspace(0, K - 1, n):
        i = min(int(t), K - 2); f = t - i; a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, K - 1)]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f**3))
    return np.array(out)
# turns, as frames (columns: where a cuboid's own x, y and z point)
def pitch(a):                     # the rear (+z) end lifts
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
def yaw(a):                       # the rear end swings towards +x
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def roll(a):                      # the +x side lifts
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
I3 = np.eye(3); FX = np.diag([-1.0, 1, 1])
def euler(Fm):
    """The cube rotation that turns a cuboid to the frame Fm (the inverse of the bone mathematics in tools/rig.py)."""
    G = FX @ Fm @ FX; b = -math.asin(max(-1, min(1, G[2, 0]))); a = math.atan2(G[2, 1], G[2, 2]); c = math.atan2(G[1, 0], G[0, 0])
    r = [-math.degrees(a), -math.degrees(b), math.degrees(c)]
    assert np.allclose(FX @ _rot(*r) @ FX, Fm, atol=1e-6), "euler"
    return [round(v, 2) for v in r]

# ---------------------------------------------------------------- the model: bones, each with cuboids
BONES = {}
def bone(name, parent, pivot, rot=(0, 0, 0)):
    BONES[name] = dict(parent=parent, pivot=np.asarray(pivot, float), rot=tuple(rot), cubes=[]); return name
def box(b, c, s, frame=I3, mat="mid", sg=1):
    """A cuboid: centre, size (along its own x, y, z), its frame, its material. sg = -1 builds its mirror image."""
    c = np.asarray(c, float) * [sg, 1, 1]; Fm = np.asarray(frame, float)
    if sg < 0: Fm = FX @ Fm @ FX
    BONES[b]["cubes"].append(dict(c=c, s=np.maximum(np.asarray(s, float), 0.4), F=Fm, mat=mat))
def frame_of(d, wide):
    """A frame whose z runs along d and whose x is as near `wide` as it can be."""
    Z = unit(d); X = np.asarray(wide, float); X = unit(X - (X @ Z) * Z); return np.stack([X, np.cross(Z, X), Z], axis=1)
def chain(b, root, d, wide, widths, thicks, lens, curl=0.0, bend=0.0, mats="foam", overlap=0.22, sg=1):
    """A spike, lock or fin: cuboids end to end, each smaller than the last, turning as they go (`curl` degrees a piece
    towards `wide`, `bend` degrees a piece out of that plane)."""
    d = unit(d); wide = np.asarray(wide, float); wide = unit(wide - (wide @ d) * d); p = np.asarray(root, float)
    for k, (w, t, l) in enumerate(zip(widths, thicks, lens)):
        if k:
            c = math.radians(curl); d, wide = unit(d * math.cos(c) + wide * math.sin(c)), unit(wide * math.cos(c) - d * math.sin(c))
            ax = np.cross(d, wide); e = math.radians(bend); d = unit(d * math.cos(e) + ax * math.sin(e))
        Fm = frame_of(d, wide); m = mats if isinstance(mats, str) else mats[min(k, len(mats) - 1)]
        cc = p + d * l / 2
        if sg < 0: cc = cc * [-1, 1, 1]; Fm = FX @ Fm @ FX
        BONES[b]["cubes"].append(dict(c=cc, s=np.array([w, t, l], float), F=Fm, mat=m)); p = p + d * l * (1 - overlap)
def rod(b, pts, n, w, t, wide, mats="horn", overlap=0.18, sg=1, a=0, z=None):
    """Cuboids along a curve through pts (pieces a..z of n), w and t their width and thickness from first to last."""
    P = spline(pts, n + 1); z = n if z is None else z
    for k in range(a, z):
        f = k / max(1, n - 1); d = P[k + 1] - P[k]; l = np.linalg.norm(d); Fm = frame_of(d, wide); cc = (P[k] + P[k + 1]) / 2
        m = mats if isinstance(mats, str) else mats[min(k, len(mats) - 1)]
        if sg < 0: cc = cc * [-1, 1, 1]; Fm = FX @ Fm @ FX
        BONES[b]["cubes"].append(dict(c=cc, s=np.array([w[0] + (w[1] - w[0]) * f, t[0] + (t[1] - t[0]) * f, l * (1 + overlap)]), F=Fm, mat=m))
    return P
def sides2(fn):
    for sg, n in ((1, "L"), (-1, "R")): fn(sg, n)
X = lambda sg, v: np.asarray(v, float) * [sg, 1, 1]

body_r = prof([0, .05, .17, .28, .40, .58, .74, .9, 1], [6.4, 7.6, 13.4, 10.6, 8.4, 11.2, 8.2, 5.4, 3.4])
FOAM = ("wet", "ice", "foam", "foam", "foam")
# the rest pose: the neck drops away behind the head and levels out at the shoulders, so the head is carried high;
# behind that the body rides a slow wave
_SLOPE = [0, -11, -22, -32, -22, -11, 0] + [-17 * math.sin((i - 5) * 0.5) for i in range(6, SEGS)]          # each segment's slope; a bone turns by the difference
REST = [_SLOPE[i + 1] - _SLOPE[i] for i in range(SEGS)]
_SWAY = [0, 0, 0] + [9 * math.sin((i - 2) * 0.46) * min(1, (i - 2) / 4) for i in range(3, SEGS + 1)]          # (and each one's turn to the side)
REST_Y = [_SWAY[i + 1] - _SWAY[i] for i in range(SEGS)]
def bump(s, at, w): return math.exp(-((s - at) / w) ** 2)

def assemble():
    BONES.clear(); rnd = np.random.default_rng(11)
    bone("dragon", None, (0, 0, 0))
    # ---------------- the head
    H = bone("head", "dragon", (0, 0, 4))
    box(H, (0, 1, -3), (13, 12, 14), I3, "mid")                                         # skull
    box(H, (0, 7.8, -2.5), (11, 2.6, 13), pitch(8), "dark")                             # crown plates, stepped
    box(H, (0, 9.6, 1.0), (7, 2.2, 8), pitch(14), "dark")
    box(H, (0, 5.6, -6.5), (10.4, 5, 9), pitch(20), "mid")                              # a raised forehead                          # (a lit rim)
    box(H, (0, 0.6, -15), (11, 8.4, 10.5), I3, "mid")                                   # the snout, stepping down to the nose
    box(H, (0, -0.3, -24.5), (9.4, 6.2, 9.5), I3, "mid")
    box(H, (0, 0.2, -31.5), (8.6, 6.6, 5.5), I3, "light")
    box(H, (0, 4.4, -31.8), (7.4, 3.0, 5.6), pitch(-8), "mid")                           # the nose: a bulb at the tip
    box(H, (0, 5.5, -13.5), (8.8, 2.0, 9.4), pitch(14), "mid")                         # plates up the bridge of the nose, each overhanging the next
    box(H, (0, 3.6, -22), (7.6, 1.8, 8.8), pitch(10), "mid")
    box(H, (0, 6.9, -9.6), (7.4, 0.8, 1.2), pitch(14), "ice"); box(H, (0, 4.8, -18), (6.4, 0.8, 1.2), pitch(10), "ice")
    box(H, (0, 5.6, -20), (1.8, 1.8, 18), pitch(11), "seam")                           # the ridge down the middle
    box(H, (0, -3.6, -21), (9.6, 1.2, 25), I3, "mouth")                                 # the roof of the mouth, and dark gums
    box(H, (0, -2.6, -34.1), (8.6, 1.4, 1.0), I3, "mouth")
    for sx, ln in ((-1.5, 2.4), (1.5, 2.4)): chain(H, (sx, -3.3, -34.0), (0, -1, 0), (1, 0, 0), (1.1, 0.7), (1.1, 0.7), (ln * 0.6, ln * 0.55), 0, 0, "tooth", 0.1)
    def face(sg, n):
        box(H, (6.2, 6.1, -10.2), (5.6, 3.4, 12.5), yaw(10) @ pitch(17), "dark", sg)         # brow ridge: heavy, overhanging the eye
        box(H, (6.7, 9.0, -5), (3, 2.2, 8), yaw(16) @ pitch(26), "dark", sg)
        box(H, (7.6, 7.3, -14.6), (2.8, 0.9, 3.4), yaw(10) @ pitch(17), "foam", sg)
        box(H, (6.25, 3.2, -10.6), (1.0, 4.4, 8.2), pitch(14), "deep", sg)              # the eye, set back under it: a dark socket,
        box(H, (6.55, 3.1, -10.6), (1.0, 2.5, 6.6), pitch(14), "seam", sg)              # a narrowed, slanting iris,
        box(H, (6.85, 3.1, -11.2), (0.8, 2.5, 1.4), pitch(14), "pupil", sg)             # one dark pupil,
        box(H, (6.95, 3.9, -12.4), (0.7, 0.9, 1.0), I3, "glow", sg)                     # one glint
        box(H, (6.7, 0.7, -10.6), (0.9, 0.8, 6.4), I3, "seam", sg)                      # (and its light on the cheek below)
        box(H, (7.4, -1.8, -2), (2.4, 7, 10.5), yaw(12), "mid", sg)                    # cheek plates, layered
        box(H, (8.3, -1.2, 1.5), (1.8, 5, 6.5), yaw(24), "light", sg)
        box(H, (6.4, -4.2, -1), (3.2, 4.2, 7), I3, "mid", sg)                           # the hinge of the jaw
        box(H, (5.75, 1.0, -16), (1.4, 4.4, 7.6), yaw(8), "band", sg)                     # plates on the side of the snout
        box(H, (5.0, 0.2, -25), (1.3, 3.6, 6.8), yaw(8), "band", sg)
        box(H, (3.0, 4.6, -34.5), (1.2, 1.2, 0.8), I3, "deep", sg)                      # nostril
        box(H, (4.4, 4.2, -32.2), (1.0, 2.6, 3.6), I3, "ice", sg)
        for z, ln, w in ((-31.2, 6.2, 2.4), (-27, 3.8, 2.0), (-23, 3.3, 1.9), (-19, 2.9, 1.8), (-15, 2.5, 1.7)):   # teeth: fangs at the front and the corner
            chain(H, (4.8, -3.6, z), (0.04, -1, 0.12), (1, 0, 0), (w, w * 0.6), (w, w * 0.6), (ln * 0.6, ln * 0.55), 0, -8, "tooth", 0.12, sg)
        chain(H, (3.5, -3.3, -33.7), (0, -1, 0), (1, 0, 0), (1.1, 0.7), (1.1, 0.7), (1.3, 1.2), 0, 0, "tooth", 0.1, sg)
    sides2(face)
    # the lower jaw: deep, hinged, held open
    J = bone("jaw", H, (0, -4.5, -3), (19, 0, 0))
    box(J, (0, -7.6, -9), (11.6, 5.8, 11), I3, "mid"); box(J, (0, -7.7, -19.5), (9.6, 5.2, 10.5), I3, "mid"); box(J, (0, -7.6, -28), (8, 4.6, 7.5), I3, "light")
    box(J, (0, -10.6, -26.5), (5.6, 2.6, 7), pitch(-8), "ice"); box(J, (0, -10.4, -14), (7.4, 1.6, 16), I3, "belly")       # chin block, throat plates
    box(J, (0, -5.0, -19.5), (9.0, 1.0, 24), I3, "mouth")                               # the floor of the mouth
    chain(J, (0, -4.3, -8), (0, 0.04, -1), (1, 0, 0), (3.6, 3.2, 2.6, 1.7), (1.3, 1.2, 1.0, 0.8), (6.5, 6, 5, 4), 0, -11, ("wet", "seam", "seam", "glow"))      # the tongue: a lick of light
    def lower(sg, n):
        box(J, (6.0, -7.2, -10), (1.4, 4.2, 9.5), yaw(8), "mid", sg)
        box(J, (4.95, -7.0, -22), (1.2, 3.2, 11), yaw(5), "band", sg)
        for z, ln, w in ((-29.2, 4.6, 2.1), (-25, 3.0, 1.8), (-21, 2.6, 1.7), (-17, 2.3, 1.6), (-13, 2.0, 1.5)):
            chain(J, (4.2, -4.8, z), (0.04, 1, 0.1), (1, 0, 0), (w, w * 0.6), (w, w * 0.6), (ln * 0.6, ln * 0.55), 0, 8, "tooth", 0.12, sg)
        chain(J, (1.6, -4.7, -31.2), (0, 1, 0), (1, 0, 0), (1.0, 0.7), (1.0, 0.7), (1.1, 1.0), 0, 0, "tooth", 0.1, sg)
    sides2(lower)
    for k, (x, z, sc) in enumerate(((0, -24, 1.0),)):                     # the beard: two tufts under the chin
        b = bone(f"beard{k}", J, (x, -11, z)); chain(b, (x, -10.8, z), (0, -0.62, 0.78), (1, 0, 0), np.array([6.4, 5.4, 3.6, 1.7]) * sc, (2.6, 2.1, 1.6, 1.0), np.array([4.2, 3.8, 3.4, 2.8]) * sc, 0, -12, FOAM)
    def horn(sg, n):
        b = bone(f"horn{n}", H, X(sg, (4.6, 8, 1)))
        box(b, (4.9, 8.6, 1.5), (5.6, 3, 6), pitch(20), "dark", sg)                     # the socket
        am = ("light", "wet", "wet", "ice", "horn", "horn", "horn")
        rod(b, [(4.6, 7, 0), (6.4, 12, 6), (8.8, 17, 16), (10.2, 19.5, 28), (10.6, 24, 39), (9.8, 29.5, 47)], 7, (5.4, 1.3), (5.4, 1.3), (1, 0, 0), am, sg=sg)
        rod(b, [(7.4, 14, 10), (8.8, 20, 10.5), (9.6, 25, 14.5), (9.2, 29, 20)], 4, (3.2, 1.0), (3.2, 1.0), (1, 0, 0), ("wet", "ice", "horn"), sg=sg)
        rod(b, [(10, 19, 26), (12.8, 22, 31), (14.8, 26.5, 37.5), (15, 31.5, 42)], 4, (2.8, 1.0), (2.8, 1.0), (1, 0, 0), ("ice", "horn"), sg=sg)
        rod(b, [(8.4, 16, 14), (11.4, 16.4, 17.5), (13.6, 18.6, 23)], 3, (2.4, 0.9), (2.4, 0.9), (0, 1, 0), ("wet", "ice", "horn"), sg=sg)
        e = bone(f"ear{n}", H, X(sg, (7.8, 0, 0)))                                       # frills behind the jaw: two fins, one over the other
        for k, (y, sc, up, cu) in enumerate(((2.6, 1.15, 0.36, 5), (-1.6, 0.9, -0.05, -3))):
            chain(e, (8.0, y, 2 + k * 1.5), (0.55, up, 0.8), (0, 1, 0), np.array([5.4, 4.6, 3.2, 1.6]) * sc, (2.0, 1.7, 1.3, 0.9), np.array([5.5, 5.5, 5, 4.5]) * sc, cu, 5, FOAM, sg=sg)
        path = [(4.6, -1.6, -31), (9.4, -4.0, -30.5), (13.0, -7.0, -26), (15.0, -6.4, -20.5), (16.2, -2.4, -13), (18.6, -1.4, -5), (20.0, -4.4, 2)]; parent = H; P = spline(path, 10)
        for k, (a, z) in enumerate(((0, 3), (3, 6), (6, 9))):                           # whiskers: from the lip beside the nostril, out and back clear of the face
            w = bone(f"whisker{n}{k}", parent, X(sg, P[a])); rod(w, path, 9, (2.6, 0.9), (2.6, 0.9), (0, 1, 0), ("wet", "ice", "ice", "foam"), sg=sg, a=a, z=z); parent = w
    sides2(horn)
    # the mane: tufts of foam in three tiers behind the skull, all swept back, each tier over the last
    for tier, (zz, count, span, r, sc, flare) in enumerate(((3.5, 2, 62, 1.0, 0.7, 0.5), (6.5, 3, 105, 0.95, 0.9, 0.34), (9.5, 2, 48, 0.85, 1.05, 0.22))):
        for k in range(count):
            th = math.radians(-span + 2 * span * k / (count - 1)); rad = np.array([math.sin(th), math.cos(th), 0.0]); tan = np.array([math.cos(th), -math.sin(th), 0.0])
            root = np.array([math.sin(th) * 6.3 * r, math.cos(th) * 6.0 * r + 0.8, zz]); k2 = sc * (0.9 + 0.2 * math.cos(th)) * (1 + 0.08 * (-1) ** k)
            b = bone(f"mane{tier}_{k}", H, root)
            chain(b, root, rad * flare + [0, 0.12, 1], tan, np.array([6.4, 6.0, 4.8, 3.2, 1.7]) * k2 ** 0.5, (2.8, 2.4, 2.0, 1.5, 1.0), np.array([6.5, 6.5, 6, 5.4, 4.6]) * k2, 0, 12, ("light", "wet", "ice", "foam", "foam"))
    # ---------------- the body: jointed segments, each a core with armour laid over it
    parent = "dragon"
    for i in range(SEGS):
        z = Z0 + i * SEG; zc = z + SEG / 2; s = (i + 0.5) / SEGS; R = float(body_r(s)); w, h = 1.5 * R, 1.72 * R
        b = bone(f"body{i}", parent, (0, 0, z), (round(REST[i], 2), round(REST_Y[i], 2), 0)); L = SEG + 1.6
        box(b, (0, 0, zc), (w, h * 0.6, L), I3, "mid"); box(b, (0, 0, zc), (w * 0.6, h, L), I3, "mid")           # the core: broad and tall
        box(b, (0, h / 2 + 0.7, zc + 0.6), (w * 0.72, 2.4, SEG + 3.0), pitch(11), "mid")                        # back plate: its rear edge lifted over the next
        box(b, (0, h / 2 + 2.3, zc - 0.5), (2.6, 2.2, SEG * 0.8), pitch(14), "ice")                              # keel: the back's edge is foam
        box(b, (0, -h / 2 - 0.3, zc), (w * 0.6, 1.6, SEG - 1.2), I3, "belly")                                    # belly plate
        swell = h * 0.09 * math.sin(i * 0.8)
        def flank(sg, n, i=i, w=w, h=h, zc=zc, z=z, b=b, swell=swell):
            box(b, (w * 0.4 + 0.45, h * 0.4 + 0.45, zc + 0.5), (h * 0.44, 2.3, SEG + 2.6), roll(-45) @ pitch(10), "mid" if i % 4 else "dark", sg)     # shoulder plate, shingled
            box(b, (w * 0.4 + 0.3, -h * 0.4 - 0.3, zc + 0.3), (h * 0.42, 2.0, SEG + 1.6), roll(-135) @ pitch(-6), "mid" if i % 3 else "deep", sg)      # lower plate (the deepest blue only here and there, low down)
            box(b, (w / 2 + 0.6, h * 0.02 + swell, zc), (1.6, h * (0.48 + 0.08 * math.sin(i * 0.8)), SEG + 1.6), I3, "band", sg)                                   # the bright band along the body
            box(b, (w / 2 + 1.2, h * 0.04 + swell, zc), (0.8, max(2.0, h * 0.15), SEG + 1.6), I3, "seam", sg)                        # and the line of light down its core
            box(b, (w * 0.3 + 0.2, -h / 2 - 0.1, zc), (1.6, 1.5, SEG + 0.8), I3, "foam", sg)                                         # foam along the edge of the belly
            if i % 3 == 2 and i < SEGS - 4: chain(b, (w / 2 + 1.5, -h * 0.34, z + 0.5), (0, 0.72, 0.69), (0, 0.69, -0.72), np.array([3.6, 3.0, 2.2, 1.2]), (1.1, 1.0, 0.9, 0.7), np.array([h * 0.2, h * 0.19, h * 0.17, h * 0.14]), 15, 0, ("ice", "foam"), sg=sg)
        sides2(flank)
        c = bone(f"crest{i}", b, (0, h / 2 + 2, z + 1))                                  # the crest: fins of foam, taller over the shoulders and the hips
        sg_ = lambda j: max(0.0, math.sin(j * 0.62 + 0.9)) ** 1.3
        surge = sg_(i); peak = surge > 0.9 and surge >= sg_(i - 1) and surge > sg_(i + 1) and i < SEGS - 3
        fade = 0.45 + 0.55 * min(1, (1 - s) / 0.2)
        if peak:                                                                        # a wave as tall as the body is thick: it leans back, rears, and hooks over forward
            kk = 2 * R / 13 * fade
            chain(c, (0, h / 2 + 1.0, z - 3), (0, 0.42, 0.91), (0, 0.91, -0.42), np.array([14, 13, 11.5, 9.5, 7.2, 5, 3, 1.6]) * kk ** 0.8, (3.2, 3.0, 2.7, 2.3, 1.9, 1.5, 1.2, 0.9), np.array([6, 5.8, 5.4, 5, 4.4, 3.8, 3.2, 2.6]) * kk, 23, 0, ("light", "wet", "wet", "ice", "foam"))
            for sg in (1, -1): chain(c, (2.2, h / 2 + 1.0, z + 3), (0.3, 0.45, 0.84), (0, 0.88, -0.47), np.array([8, 7, 5.4, 3.6, 2]) * kk ** 0.8, (2.0, 1.8, 1.5, 1.2, 0.9), np.array([5, 4.6, 4.2, 3.6, 3]) * kk, 24, 0, FOAM, sg=sg)
            for sg in (1, -1): chain(b, (w * 0.34, h * 0.5 + 0.8, z + 2), (0.68, -0.6, 0.42), (0, 0.5, 0.87), np.array([5, 4.4, 3.2, 1.9]), (1.4, 1.3, 1.1, 0.8), np.array([h * 0.22, h * 0.2, h * 0.17, h * 0.14]), 12, 0, ("ice", "foam", "foam"), sg=sg)   # foam running down off it
        else:                                                                           # between them, low foam: one lick, to one side or the other
            k = (0.34 + 0.4 * surge) * fade; sd = 1 if (i * 7) % 3 else -1
            chain(c, (sd * 0.8, h / 2 + 1.6, z + (i % 3)), (sd * 0.12, 0.5, 0.86), (0, 0.86, -0.5), np.array([7, 6, 4.4, 2.6]) * k ** 0.7, (2.2, 1.9, 1.5, 1.0), np.array([5, 4.6, 4, 3.4]) * k, 26, 0, FOAM)
        if i % 3 == 0 and 2 < i < SEGS - 2:                                             # foam breaking away under the belly
            for sg in (1, -1): chain(b, (sg * w * 0.26, -h / 2 - 0.9, z + 2), (sg * 0.3, -0.3, 0.9), (0, -0.9, -0.3), (5, 4.4, 3.2, 1.9), (1.6, 1.4, 1.1, 0.8), (4.2, 3.8, 3.4, 2.8), -24, 0, ("ice", "foam"))
        if i % 3 == 1 and i < SEGS - 2:                                                 # white wave ornaments riding beside the dragon: curls of foam, and drops flung off them
            for sg in (1, -1):
                up = 1 if (i // 3 + (sg > 0)) % 2 else -1; gap = 4.5 + 2.5 * (i % 2); y0 = up * (h / 2 + gap + (3 if up > 0 else 0))
                oz = 0.7 + 0.25 * ((i * 5 + (sg > 0)) % 4)
                chain(b, (sg * (w * 0.5 + gap * 0.8), y0, z + 1 + (i % 4)), (sg * 0.2, 0.42 * up, 0.88), (0, 0.9 * up, -0.44 * up), np.array([3.6, 3.2, 2.4, 1.5, 0.9]) * oz, (1.5, 1.4, 1.2, 1.0, 0.8), np.array([3.4, 3.2, 2.8, 2.4, 2.0]) * oz, 26 + 4 * (i % 4), 0, ("foam", "foam", "foam", "ice"))
                box(b, (sg * (w * 0.5 + gap * 0.8 + 1.5), y0 + up * 5.5, z + 9.5), (1.5, 1.5, 1.5), I3, "foam"); box(b, (sg * (w * 0.5 + gap * 0.8 - 2), y0 + up * 3.2, z + 13), (1.0, 1.0, 1.0), I3, "ice")
        if i % 2 == 0 and 2 < i < SEGS - 3:                                             # waves rolling up off the flanks
            def spray(sg, n, i=i, w=w, h=h, z=z, b=b, s=s):
                sp = bone(f"spray{n}{i}", b, X(sg, (w / 2 + 0.5, h * 0.3, z + 2))); t = (0.7 + 0.8 * bump(s, 0.17, 0.1) + 0.7 * bump(s, 0.58, 0.1)) * (1.0 if i % 4 == 0 else 0.7)
                chain(sp, (w / 2 + 0.6, h * 0.3, z + 2), (0.5, 0.45, 0.74), (0.3, 0.72, -0.62), np.array([6, 5.2, 4, 2.8, 1.5]) * t, (2.0, 1.8, 1.5, 1.2, 0.9), np.array([4.8, 4.4, 4, 3.4, 2.8]) * t, 22, 4, FOAM, sg=sg)
            sides2(spray)
        if i in (5, 17):                                                                # legs: a heavy haunch, a forearm, a broad paw
            def leg(sg, n, i=i, w=w, h=h, zc=zc, b=b):
                nm = ("F" if i == 5 else "H") + n; kt, kl = (1.75, 1.3) if i == 5 else (1.9, 1.4)
                Hp = np.array([w * 0.46, -h * 0.12, zc]); Kn = Hp + np.array([2.8, -5.4, 7.2]) * kl; A = Kn + np.array([0.4, -7.2, -5.0]) * kl
                box(b, (w * 0.5 + 1.2, h * 0.08, zc), (5.5, h * 0.66, 13), yaw(6), "mid", sg)                                         # the mass of the shoulder
                box(b, (w * 0.5 + 3.8, h * 0.22, zc - 0.5), (2.2, h * 0.52, 11), yaw(8) @ roll(-10), "dark", sg)                       # and the plate over it
                box(b, (w * 0.5 + 4.9, h * 0.44, zc + 4.0), (1.3, h * 0.3, 2.2), yaw(8) @ roll(-10), "foam", sg)
                l = bone(f"leg{nm}", b, X(sg, Hp), (50, 0, 0)); Ft = frame_of(Kn - Hp, (1, 0, 0)); mid = (Hp + Kn) / 2; tl = np.linalg.norm(Kn - Hp)
                box(l, mid, (5.4 * kt, 6.2 * kt, tl + 5), Ft, "mid", sg)
                box(l, mid + Ft @ [2.8 * kt, 0.4, -0.5], (1.8, 5.2 * kt, tl * 0.9), Ft @ yaw(-5), "dark", sg)                          # armour on the thigh, in two layers
                box(l, mid + Ft @ [3.5 * kt, 0.8, -2.0], (1.2, 3.0 * kt, tl * 0.5), Ft @ yaw(-5), "band", sg)
                chain(l, Kn + [0, 1.6, 1.0], (0.25, 0.5, 0.83), (0, 0.83, -0.5), (4.6, 3.4, 1.8), (2.0, 1.5, 1.0), (5, 4.6, 4), -10, 0, ("ice", "foam"), sg=sg)   # a tuft at the elbow
                sh = bone(f"shin{nm}", l, X(sg, Kn), (-40, 0, 0)); Fs = frame_of(A - Kn, (1, 0, 0)); sl = np.linalg.norm(A - Kn)
                box(sh, Kn, (4.6 * kt, 4.6 * kt, 4.6 * kt), Ft, "mid", sg)                                                           # the elbow: one clean block
                box(sh, (Kn + A) / 2, (4.2 * kt, 4.4 * kt, sl + 1.5), Fs, "light", sg)
                box(sh, (Kn + A) / 2 + Fs @ [0, 2.1 * kt, 0.0], (2.4 * kt, 1.2, sl * 0.8), Fs, "band", sg)                             # a guard down the shin
                ft = bone(f"foot{nm}", sh, X(sg, A))
                box(ft, A + [0, -1.4, -2.6], (5.6 * kt, 3.6, 8.5), pitch(-6), "wet", sg); box(ft, A + [0, 0.6, -1.8], (4.2 * kt, 1.6, 6), pitch(-14), "light", sg)
                chain(ft, A + [0, 0.6, 2.2], (0, 0.5, 0.86), (0, 0.86, -0.5), (4, 3, 1.6), (1.7, 1.3, 0.9), (4.4, 4, 3.4), -10, 0, ("ice", "foam"), sg=sg)                # a frill at the heel
                for dx in (-1.95, -0.65, 0.65, 1.95):                                    # four toes, each ending in a dark hooked claw
                    tx = dx * kt; fan = dx * 0.09
                    chain(ft, A + [tx, -1.9, -6.2], (fan, -0.1, -1), (1, 0, 0), (2.5, 2.2), (2.6, 2.2), (3.6, 3.0), 0, 0, ("wet", "ice"), 0.2, sg)
                    chain(ft, A + [tx + fan * 6, -2.3, -11.4], (fan, -0.25, -1), (1, 0, 0), (1.9, 1.5, 1.0), (2.1, 1.6, 1.0), (3.0, 2.8, 2.4), 0, 22, "tooth", 0.25, sg)
                chain(ft, A + [0, -1.2, 1.2], (0, -0.25, 1), (1, 0, 0), (1.8, 1.3, 0.8), (1.9, 1.4, 0.8), (2.4, 2.2, 1.8), 0, -22, "tooth", 0.25, sg)
            sides2(leg)
        parent = b
    # ---------------- the tail: a block at its tip, and a fan of long fins in two layers
    zt = Z0 + LEN - 1.0; box(parent, (0, 0, zt), (5.4, 5.4, 6), I3, "mid"); box(parent, (0, 0, zt + 1), (6.6, 3, 3.4), I3, "band")
    curls = [((0, 0.12, 0.99), (0, 1, 0), 1.25, 13), ((0, -0.3, 0.95), (0, -1, 0), 0.95, 15), ((0.34, 0.1, 0.93), (1, 0, 0), 0.75, 14), ((-0.34, 0.1, 0.93), (-1, 0, 0), 0.75, 14), ((0, 0.45, 0.89), (0, 1, 0), 0.6, 18)]
    for k, (d, wide, sc, cu) in enumerate(curls):
        b = bone(f"tail{k}", parent, (0, 0, zt))
        chain(b, (0, 0, zt), d, wide, np.array([6.5, 8.5, 9, 8.4, 7.2, 5.6, 3.8, 2.2, 1.2]) * sc ** 0.6, (3.4, 3.2, 2.9, 2.5, 2.1, 1.7, 1.3, 1.0, 0.8), np.array([7, 7.5, 7.5, 7, 6.5, 6, 5, 4.2, 3.4]) * sc, cu, 0, ("mid", "light", "wet", "wet", "ice", "ice", "foam"))
    return BONES

# ---------------------------------------------------------------- the texture: swatches of pixel art, square texels throughout
_BAND = []
def _cut_band():
    """The Azure cut's own picture (its finished frame), its crescent of water straightened out at the picture's own pixel
    size: rows across the water (its calm inner edge with the white line, the banded navy and royal strands with their
    cyan lines, the foam breaking off its outer edge), columns along it. The dragon's water is cut from this."""
    if _BAND: return _BAND[0]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RP", "textures", "particle", "bw_el_stroke_azure_full.png")
    if not os.path.exists(path): _BAND.append(None); return None
    pic = np.array(Image.open(path).convert("RGBA"))[:, 256 * 6:256 * 7].astype(float)
    A = pic[..., 3] > 0; gy, gx = np.mgrid[0:256, 0:256]; R_ = np.hypot(gx - 128, gy - 128); T_ = np.degrees(np.arctan2(gy - 128, gx - 128))
    th0, th1 = -95.0, 25.0; Lp = int(math.radians(th1 - th0) * 90); Wp = 96
    angs = np.linspace(th0, th1, 60); ins, outs = [], []
    for a_ in angs:
        m = A & (np.abs(T_ - a_) < 3) & (R_ > 50)
        ins.append(np.percentile(R_[m], 3) if m.sum() > 10 else 60); outs.append(np.percentile(R_[m], 97) if m.sum() > 10 else 120)
    k_ = np.ones(9) / 9; ins = np.convolve(np.pad(ins, 4, mode="edge"), k_, "valid"); outs = np.convolve(np.pad(outs, 4, mode="edge"), k_, "valid")
    yy, xx = np.mgrid[0:Wp, 0:Lp].astype(float)
    th = np.radians(th0 + (th1 - th0) * (xx + 0.5) / Lp); q = (xx + 0.5) / Lp * (len(angs) - 1)
    ri = np.interp(q, np.arange(len(angs)), ins); ro = np.interp(q, np.arange(len(angs)), outs); r = ri + (ro - ri) * (yy + 0.5) / Wp
    px = np.clip(np.round(128 + r * np.cos(th)).astype(int), 0, 255); py = np.clip(np.round(128 + r * np.sin(th)).astype(int), 0, 255)
    band = pic[py, px]; _BAND.append(band); return band
# where across the cut's water each material is taken from (rows of the straightened band, 0 its inner edge, 96 its foam)
CUT = {"deep": 20, "dark": 28, "mid": 34, "light": 42, "band": 0, "wet": 50, "foam": 64, "ice": 58}


# the water as the Azure cut paints it (elemfx.stroke_azure_tide / waterstyle): strands of navy, deep blue and royal blue
# winding along, a navy gap under each, a broken cyan line on its lit edge and now and then a white glint; foam in white
# crests rolling over, sky blue in their hollows, royal-blue holes in it
CUTPAL = {"deep": ((17, 34, 76), (20, 44, 92), (17, 34, 76), (22, 52, 106)), "dark": ((22, 52, 106), (20, 44, 92), (32, 82, 146), (22, 52, 106)),
          "mid": ((32, 82, 146), (22, 52, 106), (32, 82, 146), (47, 103, 163)), "light": ((32, 82, 146), (47, 103, 163), (62, 124, 180), (32, 82, 146)),
          "band": ((47, 103, 163), (124, 178, 206), (62, 124, 180), (124, 178, 206)), "wet": ((32, 82, 146), (47, 103, 163), (124, 178, 206), (32, 82, 146))}


def swatch(mat, rnd):
    yy, xx = np.mgrid[0:SW, 0:SW].astype(float); ph = float(rnd.uniform(0, 6.283)); ph2 = float(rnd.uniform(0, 6.283))
    if mat in CUTPAL:                                                                    # strands of water winding along (x runs along the part)
        pal = np.array(CUTPAL[mat], float); nb = 4 if mat in ("band", "wet") else 5
        k = yy / SW * nb + 0.55 * np.sin(2 * np.pi * xx / SW + ph + yy * 0.12) + 0.25 * np.sin(4 * np.pi * xx / SW + ph2)
        b_ = np.floor(k).astype(int); fr = k - b_
        img = pal[np.mod(b_ * 3 + int(ph * 3), len(pal))].copy()
        img[fr < 0.13] = (17, 34, 76) if mat != "band" else (32, 82, 146)                                     # (the gap under each strand)
        lit = (fr > 0.84) & (np.sin(2 * np.pi * 2 * xx / SW + b_ * 1.7 + ph) > -0.3)
        img[lit] = (124, 178, 206) if mat not in ("band",) else (190, 216, 218)                               # (its broken cyan line)
        gl = (fr > 0.84) & (np.sin(2 * np.pi * 3 * xx / SW + b_ * 2.9 + ph2) > 0.85)
        img[gl] = (246, 240, 222)                                                                             # (a glint)
        if mat == "wet":                                                                                      # (foam riding it: a few white flecks)
            for _ in range(4):
                x, y = int(rnd.integers(0, SW - 3)), int(rnd.integers(0, SW - 2)); img[y:y + 2, x:x + 3] = (246, 240, 222); img[y + 1, x + 1] = (176, 204, 212)
        return np.clip(img, 0, 255).astype(np.uint8)
    if mat in ("foam", "ice", "belly"):                                                  # foam: white crests rolling over, sky blue in their hollows
        sky, skyd, pale = np.array((176, 204, 212), float), np.array((132, 172, 194), float), np.array((226, 228, 216), float)
        n = 4 if mat == "foam" else 3; per = SW / n
        u = np.mod(yy + 3 * np.sin(2 * np.pi * xx / SW + ph) + 1.5 * np.sin(4 * np.pi * xx / SW + ph2), per) / per   # (across one crest: they roll along the part)
        crest = xx % (SW / 2) / (SW / 2)
        img = np.zeros((SW, SW, 3)); img[:] = (246, 240, 222)
        hollow = (u > 0.62 + 0.15 * np.sin(2 * np.pi * crest + ph2)); img[hollow] = sky
        img[hollow & (u > 0.86)] = skyd if mat != "belly" else sky
        img[(u > 0.58) & (u < 0.66) & ~hollow] = pale
        if mat == "foam":
            for _ in range(3):
                x, y = int(rnd.integers(2, SW - 4)), int(rnd.integers(2, SW - 3)); img[y:y + 2, x:x + 3] = (32, 82, 146)   # (royal-blue holes, as the cut's foam)
        if mat == "ice": img = img * 0.92 + np.array(ICE2, float) * 0.08
        return np.clip(img, 0, 255).astype(np.uint8)
    return _swatch_old(mat, rnd)


def _swatch_old(mat, rnd):
    """One material's swatch: its base colour, with long thin streaks of lighter and darker running across it (along the body)."""
    c = [np.array(v) for v in MATS[mat]]; img = np.zeros((SW, SW, 3), np.uint8); img[:] = c[2]
    if mat not in ("glow", "seam"):                                                      # grain: little patches a shade lighter or darker than the base
        g = rnd.integers(0, 6, (SW // 2, SW)).repeat(2, axis=0); mixd = (c[2] * 0.7 + c[1] * 0.3).astype(np.uint8); mixl = (c[2] * 0.7 + c[3] * 0.3).astype(np.uint8)
        img[g == 0] = mixd; img[g == 1] = mixl
    if mat in ("mouth", "pupil"):
        for _ in range(8): x, y = rnd.integers(0, SW - 3), rnd.integers(0, SW); img[y, x:x + 3] = c[3]
        return img
    for kind, count in ((3, 16), (1, 7), (4, 5)):                                        # lighter streaks, a few darker ones, glints
        if mat == "foam" and kind == 1: count = 10
        if mat in ("glow", "seam") and kind == 1: count = 0
        if mat == "seam" and kind == 3: count = 5
        for _ in range(count):
            ln = int(rnd.integers(4, 11)) if kind != 4 else int(rnd.integers(2, 5)); x, y = int(rnd.integers(0, SW)), int(rnd.integers(0, SW))
            for j in range(ln): img[y, (x + j) % SW] = c[kind]
    if mat in ("dark", "deep", "mid", "light", "band", "wet"):                          # water running along it: undulating 1px lines, broken
        for q in range(3):
            y0, ph, amp = int(rnd.integers(0, SW)), float(rnd.uniform(0, 6.3)), float(rnd.uniform(1.0, 2.5))
            for x in range(SW):
                if math.sin(x * 0.5 + ph * 3) > -0.4: img[int(y0 + amp * math.sin(x / SW * 2 * math.pi + ph)) % SW, x] = c[4] if q == 0 else c[3]
    if mat == "foam":                                                                    # royal-blue holes in the foam, as the cut's
        for _ in range(3):
            x, y = int(rnd.integers(2, SW - 4)), int(rnd.integers(2, SW - 3)); img[y:y + 2, x:x + 3] = AZ
    if mat in ("foam", "ice"):                                                           # sparse strokes of the foam's own shadow
        for _ in range(2 if mat == "ice" else 0): x, y = int(rnd.integers(0, SW - 5)), int(rnd.integers(0, SW)); img[y, x:x + int(rnd.integers(3, 6))] = c[0]
    if mat == "horn":
        for x in range(2, SW, 6): img[:, x] = c[1]
    return img
def texture():
    rnd = np.random.default_rng(5); atlas = np.zeros((TEX_H, TEX_W, 4), np.uint8); atlas[..., 3] = 255
    for i, mat in enumerate(ORDER):
        sw = swatch(mat, rnd).astype(float)
        for lv, sh in enumerate(SHADES):
            if mat in LIT: tint = np.ones(3) * (1 - (1 - sh) * 0.25)                     # the band and the eyes hardly darken
            elif mat in PALEMATS: k = 1 - (1 - sh) * PALE_K; tint = np.array([k ** PALE_EXP[0], k ** PALE_EXP[1], k ** PALE_EXP[2]])     # foam in shade: ice blue, never grey
            else: k = 1 - (1 - sh) * 0.55; tint = np.array([k ** 1.1, k ** 1.15, k ** 0.4])    # the body in shade stays a clear azure
            px = np.clip(sw * tint, 0, 255)
            atlas[lv * SW:(lv + 1) * SW, i * SW:(i + 1) * SW, :3] = px; atlas[256 + lv * SW:256 + (lv + 1) * SW, i * SW:(i + 1) * SW, :3] = px.transpose(1, 0, 2)
    return atlas

# ---------------------------------------------------------------- the water the dragon is made from, as flat strokes
# The currents that gather into the dragon are painted in the dragon's own colours and at its own texel size, so that
# stroke and dragon are plainly the same water: a band of bright cyan with a line of light in it, azure and royal blue
# on the inside of the curve, and along the outside white foam in scallops, like the crests on the dragon's back.
def _water(v, out):
    """Colours across a ribbon of water: v from -1 (inner edge) to 1 (outer edge); `out`: beyond the edge, in a scallop of foam."""
    c = np.zeros(v.shape + (4,), np.uint8)
    for lo, col in ((-9, ROYAL), (-0.62, AZ), (-0.15, CY), (0.05, LCY), (0.24, CY), (0.42, ICE2), (0.6, WHITE)): c[v >= lo] = (*col, 255)
    c[out] = (*WHITE, 255); c[(np.abs(v) > 1) & ~out] = 0
    return c
CURRENT_REVEAL = ((0.0, 0.3), (0.0, 0.62), (0.0, 1.0), (0.2, 1.0), (0.48, 1.0), (0.74, 1.0), (0.9, 1.0)); CURRENT_PX = 96
LINE = (10, 34, 120)
def _stripes(v):
    """A ribbon of water in stripes: v from -1 (inner edge) to 1 (outer edge)."""
    c = np.zeros(v.shape + (4,), np.uint8)
    for lo, col in ((-9, LINE), (-0.88, COBALT), (-0.6, LINE), (-0.52, ROYAL), (-0.3, AZ), (-0.12, WHITE), (-0.04, CY), (0.22, LINE), (0.3, LCY), (0.5, AZ2), (0.72, WHITE), (0.88, LINE)): c[v >= lo] = (*col, 255)
    c[np.abs(v) > 1] = 0
    return c
def _foam(img, cx, cy, rad, curl=True):
    """A ball of foam at (cx, cy): white, outlined, with the curl of the wave drawn inside it."""
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy); a = np.degrees(np.arctan2(cy - yy - 0.5, xx + 0.5 - cx)) % 360
    img[(d <= rad + 1) & (d > rad)] = (*LINE, 255); img[d <= rad] = (*WHITE, 255)
    if curl and rad >= 3: img[(np.abs(d - rad * 0.5) < 0.6) & (a > 40) & (a < 300)] = (*PERI, 255); img[(d < 0.8)] = (*PERI, 255)
def current_sheet():
    """bw_el_current: a crescent of water, drawn from its tail to its breaking head and then wiped from the tail (7 frames)."""
    N = CURRENT_PX; yy, xx = np.mgrid[0:N, 0:N]; dx, dy = xx + 0.5 - N / 2, N / 2 - (yy + 0.5); rad = np.hypot(dx, dy); ang = np.degrees(np.arctan2(dy, dx)) % 360
    t = np.where((ang <= 300) & (ang >= 60), (300 - ang) / 240, -1.0)                    # the stroke runs clockwise from 300 deg to 60 deg
    R0 = 30.0; thick = lambda q: np.where(q < 0.9, 1.6 + 6.4 * np.clip(q, 0, 1) ** 1.1, (1.6 + 6.4 * 0.9 ** 1.1) * np.clip((1 - q) / 0.1, 0, 1) ** 0.6)
    v = (rad - R0) / np.maximum(thick(t), 0.01); img = _stripes(v); img[(t < 0) | (t > 1)] = 0
    tt = np.full((N, N), -1.0); tt[:] = t
    rnd = np.random.default_rng(3)
    band = (v > 0.88) & (v <= 1.38) & (t > 0.16) & (t < 0.97); img[(v > 1.38) & (v <= 1.55) & (t > 0.15) & (t < 0.98)] = (*LINE, 255); img[band] = (*WHITE, 255)      # a rim of foam along the outer edge
    tj = 0.2; j = 0
    while tj < 0.97:                                                                      # and on it, clumps of foam of all sizes, each with its curl, larger towards the head
        a = math.radians(300 - 240 * tj); rj = (1.8 + 3.8 * tj) * rnd.uniform(0.7, 1.25); rr = R0 + float(thick(np.array(tj))) * 1.2 + rj * 0.5
        for (da, dr, kr) in ((0.0, 0.0, 1.0), (rnd.uniform(0.05, 0.09), rj * 0.9, 0.62)):
            cx, cy = N / 2 + math.cos(a - da) * (rr + dr), N / 2 - math.sin(a - da) * (rr + dr); _foam(img, cx, cy, rj * kr); tt[np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) <= rj * kr + 1] = tj
        if j % 2: ox, oy = N / 2 + math.cos(a + 0.12) * (rr + rj * 2 + rnd.uniform(1, 4)), N / 2 - math.sin(a + 0.12) * (rr + rj * 2 + rnd.uniform(1, 4)); _foam(img, ox, oy, 1.1, False); tt[np.hypot(xx + 0.5 - ox, yy + 0.5 - oy) <= 2.2] = tj
        tj += rnd.uniform(0.07, 0.14); j += 1
    sheet = np.zeros((N, N * len(CURRENT_REVEAL), 4), np.uint8)
    for i, (lo, hi) in enumerate(CURRENT_REVEAL):
        fr = img.copy(); fr[(tt < lo) | (tt > hi + 0.02)] = 0; sheet[:, i * N:(i + 1) * N] = fr
    return Image.fromarray(sheet, "RGBA")
ROPE_PX, ROPE_FRAMES = (80, 48), 6
def rope_sheet():
    """bw_el_rope: a length of the rope of water, as thick as the dragon's body: its crest rises and falls and its foam runs along it (6 frames)."""
    W, H = ROPE_PX; yy, xx = np.mgrid[0:H, 0:W]; u = (xx + 0.5) / W; sheet = np.zeros((H, W * ROPE_FRAMES, 4), np.uint8); ends = np.clip(np.minimum(u, 1 - u) / 0.05, 0.6, 1)
    for f in range(ROPE_FRAMES):
        ph = f * 2 * math.pi / ROPE_FRAMES; swell = 1 + 0.16 * np.sin(u * 2 * math.pi - ph); th = 15.0 * ends * swell
        v = (27.0 - (yy + 0.5)) / np.maximum(th, 0.01)
        clump = np.maximum(0, np.sin(u * 4 * math.pi - ph * 2)) * np.maximum(0, np.sin(u * 14 * math.pi + 1.3 - ph)) + 0.5 * np.maximum(0, np.sin(u * 6 * math.pi + 0.7 - ph * 3)) ** 3
        out = (v > 1) & (v <= 1 + 0.3 * clump)
        fr = _stripes(v)
        for j in range(2):
            x0 = ((j + 0.3) / 2 + f / (2.0 * ROPE_FRAMES)) % 1 * W; rj = 2.8 + 1.8 * ((j + f) % 2); top = 27.0 - float(th[0, int(x0) % W]); _foam(fr, x0, top - rj * 0.3, rj)
        sheet[:, f * W:(f + 1) * W] = fr
    return Image.fromarray(sheet, "RGBA")

# ---------------------------------------------------------------- faces
FACES = (("north", (0, 0, -1), 0, 1), ("south", (0, 0, 1), 0, 1), ("east", (1, 0, 0), 2, 1), ("west", (-1, 0, 0), 2, 1), ("up", (0, 1, 0), 0, 2), ("down", (0, -1, 0), 0, 2))
def _rest():
    out = {}
    def w(name):
        if name not in out:
            b = BONES[name]; Rm = FX @ _rot(*b["rot"]) @ FX; out[name] = (w(b["parent"]) @ Rm) if b["parent"] else Rm
        return out[name]
    for n in BONES: w(n)
    return out
def faces(cube, Rb, n):
    """For each face of a cuboid: its name, its rectangle in the atlas (u, v, w, h), its normal in the cuboid's frame."""
    out = []; lv = {}
    for name, nl, a, bx in FACES:
        s = 0.5 + 0.5 * float((Rb @ cube["F"] @ np.array(nl, float)) @ LIGHT); lv[name] = s
    lv["east"] = lv["west"] = (lv["east"] + lv["west"]) / 2                             # (which of the two the game calls east is not relied on)
    for j, (name, nl, a, bx) in enumerate(FACES):
        fw, fh = min(SW, max(1.0, cube["s"][a])), min(SW, max(1.0, cube["s"][bx])); level = int(round((1 - lv[name]) * (len(SHADES) - 1)))
        hsh = (n * 7919 + j * 104729) & 0xffff; u0 = hsh % max(1, int(SW - fw) + 1); v0 = (hsh // 37) % max(1, int(SW - fh) + 1)
        turned = 256 if name in ("up", "down") else 0                                    # (streaks run along the part on every face)
        out.append((name, (ORDER.index(cube["mat"]) * SW + u0, turned + level * SW + v0, round(float(fw), 2), round(float(fh), 2)), nl))
    return out

def build():
    assemble(); tex = texture(); rest = _rest(); bones = []; n = 0
    for name, b in BONES.items():
        d = {"name": name, "pivot": [round(float(v), 3) for v in b["pivot"]]}
        if b["parent"]: d["parent"] = b["parent"]
        if any(b["rot"]): d["rotation"] = list(b["rot"])
        cubes = []
        for q in b["cubes"]:
            n += 1; q["faces"] = faces(q, rest[name], n); r = euler(q["F"])
            e = {"origin": [round(float(v), 3) for v in q["c"] - q["s"] / 2], "size": [round(float(v), 3) for v in q["s"]],
                 "uv": {nm: {"uv": [u, v], "uv_size": [fw, fh]} for nm, (u, v, fw, fh), _ in q["faces"]}}
            if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 3) for v in q["c"]]; e["rotation"] = r
            cubes.append(e)
        if cubes: d["cubes"] = cubes
        bones.append(d)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.bw.{NAME}", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 96 if NAME != "water_dragon" else 48, "visible_bounds_height": 72 if NAME != "water_dragon" else 16, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}
    build.cubes = n
    return Image.fromarray(tex, "RGBA"), geo, animation()

# ---------------------------------------------------------------- how it moves
MANE = ((0, 2), (1, 3), (2, 2)); TAILS = 5; BEARDS = 1
COIL_Y, COIL_X = 1.0, -0.045
def swim(t, coil=0.0, life=None):
    """Rotations (degrees, added to each bone's rest rotation) at time t of the swim, wound by `coil` degrees a joint;
    with `life`, also how far each part has grown that long after the dragon appeared. The animation file says the same in Molang."""
    out = {}
    for i in range(SEGS):
        k = 0.5 + 0.8 * i / SEGS
        wv = 1 - abs(coil) * 0.085
        out[f"body{i}"] = (math.cos(math.radians(t * 260 - i * 24)) * 7.0 * k * wv + coil * COIL_X, math.sin(math.radians(t * 260 - i * 16)) * 15.0 * k * wv + coil * COIL_Y, 0)
        if life is not None: out[("scale", f"body{i}")] = min(1, max(0.01, (life * 25 - i * 0.3) / 3))
        out[f"crest{i}"] = (math.sin(math.radians(t * 420 - i * 50)) * 6, 0, 0)
    if life is not None: out[("scale", "head")] = min(1, max(0.3, life * 3.5))
    out["jaw"] = (9 + math.sin(math.radians(t * 300)) * 5, 0, 0)
    out["head"] = (-math.cos(math.radians(t * 190)) * 5, -math.sin(math.radians(t * 150)) * 3, 0)
    return out
def smooth(props, rate=15):
    """Molang for a client entity's pre_animation: each property eased towards its new value frame by frame (a property is only told
    twenty times a second, and would step). Angles (yaw, roll) go the short way round. In its first moments it takes them as they are."""
    out = [f"variable.ease = query.life_time < 0.12 ? 1 : 1 - math.exp(-{rate} * math.min(query.delta_time, 0.1));"]
    for p in props:
        v, q = f"variable.{p}", f"query.property('bw:{p}')"; was = f"({v} ?? {q})"
        out.append(f"{v} = {was} + math.min_angle({q} - {was}) * variable.ease;" if p in ("yaw", "roll") else f"{v} = {was} + ({q} - {was}) * variable.ease;")
    return out
AZURE_SMOOTH = ["yaw", "pitch", "bank", "size", "gape", "emerge", "rush"] + [f"{c}{j}" for c in "kq" for j in range(7)]
def animation():
    azure = NAME != "water_dragon"                              # (variable.*: the properties, eased frame by frame - SMOOTH below)
    bones = {"dragon": {"rotation": ["variable.pitch" if azure else "query.property('bw:pitch')", "variable.yaw - query.body_y_rotation" if azure else 0, 0], "scale": "variable.size" if azure else "query.property('bw:size')"},
             "head": {"rotation": ["-math.cos(query.life_time * 110) * 3" if azure else "-math.cos(query.life_time * 190) * 5", "-math.sin(query.life_time * 90) * 3 + math.clamp(variable.k0 * 1.6, -14, 14)" if azure else "-math.sin(query.life_time * 150) * 3", "variable.bank" if azure else 0], "scale": "math.clamp(query.life_time * 3.5, 0.3, 1)"},
             # the jaws work as it swims, and gape wide in its first second: the roar
             "jaw": {"rotation": ["9 + math.sin(query.life_time * 300) * 5 + (query.life_time < 1.0 ? 20 * math.sin(query.life_time * 180) : 0)" + (" + variable.gape * 34" if NAME != "water_dragon" else ""), 0, 0]}}
    for i in range(SEGS):
        k = 0.5 + 0.8 * i / SEGS
        # a wave runs down the chain, up and down and side to side; and each segment swells out of nothing in turn, head
        # first, in the dragon's first second - the body growing out of the gathered water
        sw = " * query.property('bw:sway')" if NAME != "water_dragon" else ""                     # (the Azure Dragon's undulation can swell)
        # (the Azure Dragon's head leads: as it dips, its neck and shoulders bend back against the dip, so the body behind
        #  runs on level and follows it down, instead of the whole length swinging up about the head)
        dip = f" - variable.pitch * {1 / 12:.4f} * (1 - query.property('bw:flat'))" if azure and i < 12 else ""
        # (the Azure Dragon's body can lie along the way its head has come: bw:k0..k6 are the bend, degrees a joint, at
        #  seven points down it - the script reads them off the path - and bw:flat lays its own resting S-curve straight)
        follow = ""; old = ""; wx = wy = ""
        if azure:
            j = min(5, i * 6 // SEGS); x0 = j * SEGS / 6; w = (i - x0) / (SEGS / 6)
            follow = f" + variable.k{j} * {1 - w:.3f} + variable.k{j + 1} * {w:.3f} - query.property('bw:flat') * {REST_Y[i]:.2f}"
            dip += f" - query.property('bw:flat') * {REST[i]:.2f} + variable.q{j} * {1 - w:.3f} + variable.q{j + 1} * {w:.3f}"       # (and up and down, as its head went)
            # Lying along its way, the wave that runs down it is written as headings, not as bends: joint i points H_i off the way,
            # H growing from nothing at the head, and each joint turns by H_i - H_(i-1). So no part of the wave adds up down the
            # chain: the body ripples in place about its way, and the tail never swings round with the head's beat.
            old = " * (1 - query.property('bw:flat'))"; H = lambda q, amp, per: amp * min(1.0, max(0.0, q / 9)) * complex(math.cos(math.radians(per * q)), -math.sin(math.radians(per * q)))
            for amp, per, rate, off in ((26.0, 21.0, 130, 0), (11.0, 25.0, 130, 70)):
                z_ = H(i, amp, per) - (H(i - 1, amp, per) if i else 0); term = f" + math.sin(query.life_time * {rate} + {math.degrees(math.atan2(z_.imag, z_.real)) + off:.1f}) * {abs(z_):.2f} * query.property('bw:sway') * query.property('bw:flat')" if abs(z_) > 0.01 else ""
                if amp > 20: wy = term
                else: wx = term
        bones[f"body{i}"] = {"rotation": [f"math.cos(query.life_time * 260 - {i * 24}) * {7.0 * k:.2f}{sw}{old} * (1 - math.abs(query.property('bw:coil')) * 0.085) + query.property('bw:coil') * {COIL_X}{dip}{wx}",
                                          f"math.sin(query.life_time * 260 - {i * 16}) * {15.0 * k:.2f}{sw}{old} * (1 - math.abs(query.property('bw:coil')) * 0.085) + query.property('bw:coil') * {COIL_Y}{follow}{wy}", 0],
                             "scale": f"math.clamp((query.life_time * 25 - {i * 0.3:.2f}) / 3, 0.01, 1)" if NAME == "water_dragon" else
                                      # (the Azure Dragon can come out of a gate: only so many segments of it are through, `bw:emerge`; the one
                                      #  passing through it swells out from its front edge)
                                      f"math.clamp(math.min((query.life_time * 25 - {i * 0.3:.2f}) / 3, variable.emerge - {i}), 0.01, 1)"}
        bones[f"crest{i}"] = {"rotation": [f"math.sin(query.life_time * 420 - {i * 50}) * 6", 0, 0]}
        if i % 2 == 0 and 2 < i < SEGS - 3:
            for n in "LR": bones[f"spray{n}{i}"] = {"rotation": [0, f"math.sin(query.life_time * 400 - {i * 40}) * {'-' if n == 'R' else ''}7", 0]}
    for n in "LR":
        for k in range(3): bones[f"whisker{n}{k}"] = {"rotation": [f"math.sin(query.life_time * 260 - {k * 70}) * 8", f"math.cos(query.life_time * 220 - {k * 65}) * {'-' if n == 'R' else ''}10", 0]}
        bones[f"ear{n}"] = {"rotation": [0, f"math.sin(query.life_time * 330) * {'-' if n == 'R' else ''}8", 0]}
        for leg in ("F", "H"):
            trail = lambda a: f" * (1 - 0.7 * variable.rush) + {a} * variable.rush" if azure else ""      # (flying hard, its legs lie back along it)
            bones[f"leg{leg}{n}"] = {"rotation": [f"math.sin(query.life_time * 190 - {60 if leg == 'H' else 0}) * 9{trail(44)}", 0, 0]}
            bones[f"shin{leg}{n}"] = {"rotation": [f"math.sin(query.life_time * 190 - {100 if leg == 'H' else 40}) * 7{trail(45)}", 0, 0]}
            if azure: bones[f"foot{leg}{n}"] = {"rotation": ["25 * variable.rush", 0, 0]}
    for layer, count in MANE:
        for k in range(count): bones[f"mane{layer}_{k}"] = {"rotation": [f"math.sin(query.life_time * 380 - {k * 47 + layer * 90}) * 5", f"math.cos(query.life_time * 340 - {k * 53}) * 5", 0]}
    for k in range(TAILS): bones[f"tail{k}"] = {"rotation": [f"math.sin(query.life_time * 300 - {k * 40}) * 8", f"math.cos(query.life_time * 260 - {k * 33}) * 6", 0]}
    for k in range(BEARDS): bones[f"beard{k}"] = {"rotation": [f"math.sin(query.life_time * 320 - {k * 50}) * 7", 0, 0]}
    return {"format_version": "1.8.0", "animations": {f"animation.bw.{NAME}.swim": {"loop": True, "bones": bones}}}

def write(rp, blockbench=None):
    tex, geo, anim = build()
    for sub in ("models/entity", "textures/entity", "animations"): os.makedirs(os.path.join(rp, sub), exist_ok=True)
    tex.save(os.path.join(rp, "textures", "entity", f"bw_{NAME}.png"))
    json.dump(geo, open(os.path.join(rp, "models", "entity", f"bw_{NAME}.geo.json"), "w"), separators=(",", ":"))
    json.dump(anim, open(os.path.join(rp, "animations", f"bw_{NAME}.animation.json"), "w"), indent=1)
    if blockbench:
        os.makedirs(blockbench, exist_ok=True); tex.save(os.path.join(blockbench, f"{NAME}.png"))
        json.dump(geo, open(os.path.join(blockbench, f"{NAME}.geo.json"), "w"), indent=1); json.dump(anim, open(os.path.join(blockbench, f"{NAME}.animation.json"), "w"), indent=1)
    return tex.size, build.cubes

# ---------------------------------------------------------------- preview (the same bone mathematics as tools/rig.py)
def _world(pose):
    out = {}
    def w(name):
        if name in out: return out[name]
        b = BONES[name]; p = flip(b["pivot"]); r = [a + c for a, c in zip(b["rot"], pose.get(name, (0, 0, 0)))]
        M = _mat(np.eye(3), p) @ _mat(_rot(*r) * pose.get(("scale", name), 1.0), np.zeros(3)) @ _mat(np.eye(3), -p)
        out[name] = (w(b["parent"]) @ M) if b["parent"] else M
        return out[name]
    for n in BONES: w(n)
    return out
CORN = {"north": ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)), "south": ((1, 1, 1), (-1, 1, 1), (-1, -1, 1), (1, -1, 1)), "east": ((1, 1, -1), (1, 1, 1), (1, -1, 1), (1, -1, -1)),
        "west": ((-1, 1, 1), (-1, 1, -1), (-1, -1, -1), (-1, -1, 1)), "up": ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)), "down": ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))}
def posed(pose, only=None):
    """Every face of the model as the game shows it in this pose: corner positions, texture coordinates (pixels), quads."""
    Ms = _world(pose); V, UV, Q = [], [], []
    for name, b in BONES.items():
        if only and not only(name): continue
        for q in b["cubes"]:
            for nm, (u, v, fw, fh), _ in q["faces"]:
                loc = np.array(CORN[nm], float) * q["s"] / 2; p = q["c"] + loc @ q["F"].T
                h = np.concatenate([p * [-1, 1, 1], np.ones((4, 1))], axis=1); i0 = len(V) * 4
                V.append((Ms[name] @ h.T).T[:, :3]); UV.append(np.array([[u, v], [u + fw, v], [u + fw, v + fh], [u, v + fh]]) + [[0.01, 0.01], [-0.01, 0.01], [-0.01, -0.01], [0.01, -0.01]]); Q.append([i0, i0 + 1, i0 + 2, i0 + 3])
    return np.concatenate(V), np.concatenate(UV), np.array(Q)
def render(V, UV, Q, tex, yaw_, pitch_, scale, size, centre, ss=2):
    """A plain z-buffered rasteriser: the texture as painted, unlit (the game draws the dragon at full brightness too)."""
    a, b = math.radians(yaw_), math.radians(pitch_)
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    q = ((Rx @ Ry) @ (V - centre).T).T; W, H = size[0] * ss, size[1] * ss; sc = scale * ss
    sx = W / 2 + q[:, 0] * sc; sy = H / 2 - q[:, 1] * sc; sz = q[:, 2]
    img = np.zeros((H, W, 3), np.uint8); img[:] = (10, 16, 36); zb = np.full((H, W), -1e9); T = np.asarray(tex)
    tris = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    for i0, i1, i2 in tris:
        x0, y0, x1, y1, x2, y2 = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: continue
        xa, xb = max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1); ya, yb = max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1)
        if xa > xb or ya > yb: continue
        gx = np.arange(xa, xb + 1)[None, :] + 0.5; gy = np.arange(ya, yb + 1)[:, None] + 0.5
        l0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den; l1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den; l2 = 1 - l0 - l1
        z = l0 * sz[i0] + l1 * sz[i1] + l2 * sz[i2]; ok = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4) & (z > zb[ya:yb + 1, xa:xb + 1])
        if not ok.any(): continue
        tu = np.clip((l0 * UV[i0, 0] + l1 * UV[i1, 0] + l2 * UV[i2, 0]).astype(int), 0, T.shape[1] - 1); tv = np.clip((l0 * UV[i0, 1] + l1 * UV[i1, 1] + l2 * UV[i2, 1]).astype(int), 0, T.shape[0] - 1)
        tex_ = T[tv, tu]
        if T.shape[2] == 4: ok &= tex_[..., 3] > 127                                    # cut-outs (the storyboard's strokes)
        zb[ya:yb + 1, xa:xb + 1][ok] = z[ok]; img[ya:yb + 1, xa:xb + 1][ok] = tex_[ok][:, :3]
    return Image.fromarray(img, "RGB").resize(size, Image.LANCZOS)
def preview(path, t=0.6):
    tex, _, _ = build(); V, UV, Q = posed(swim(t)); mid = np.array([0.0, 2.0, LEN / 2 - 14])
    side = render(V, UV, Q, tex, 90, 0, 3.6, (1500, 380), mid + [0, -8, 14])
    front = render(V, UV, Q, tex, 40, 16, 4.0, (1500, 600), mid + [0, -6, 10])
    chest = render(V, UV, Q, tex, 48, 14, 9.5, (1500, 700), np.array([0.0, 0.0, 34.0])); back = render(V, UV, Q, tex, -140, 20, 4.0, (1500, 520), mid + [0, -6, 10])
    near = lambda n: not n.startswith(("body", "crest", "spray", "leg", "shin", "foot", "tail")) or n in ("body0", "body1", "body2", "body3", "body4", "crest0", "crest1", "crest2", "crest3", "sprayL0", "sprayR0", "sprayL2", "sprayR2")
    Vh, UVh, Qh = posed(swim(t), near)
    head = render(Vh, UVh, Qh, tex, 62, 8, 11, (750, 560), np.array([0.0, 4.0, -8.0])); face = render(Vh, UVh, Qh, tex, 146, 10, 11, (750, 560), np.array([0.0, 4.0, -8.0]))
    out = Image.new("RGB", (1500, 380 + 600 + 560), (10, 16, 36)); out.paste(side, (0, 0)); out.paste(front, (0, 380)); out.paste(head, (0, 980)); out.paste(face, (750, 980))
    out.save(path)
    more = Image.new("RGB", (1500, 700 + 520), (10, 16, 36)); more.paste(chest, (0, 0)); more.paste(back, (0, 700)); more.save(path.replace(".png", "_2.png"))

if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--variant":        # (build.py: the Azure Dragon, written straight into the pack)
    NAME = sys.argv[2] + "_dragon"; print(NAME, write(sys.argv[3])); sys.exit(0)
if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "water_dragon_model_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
