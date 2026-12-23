"""The Black Dragon (흑룡), bw:black_dragon and the model of bw:black_flight: the Azure Dragon's bones and joints, and nothing else of it. Where that one is water this one is
stone and iron: plates of obsidian lapping one another down its length, a violet light showing in the seams between them; no waves on its back but a row of long blades,
swept to the tail; horns like scythes laid back over its neck, and a second pair at the jaw; a mane like smoke, black, burning violet at its ends; eyes of the same light.

    python3 tools/black3d.py out.png        the look of it   (--write <RP>: its files)
"""
import math, sys
import numpy as np
import azure3d as A
import dragon3d as D
from dragon3d import box, chain, rod, bone, frame_of, pitch, yaw, roll, I3, sides2, X, BONES, SEG, SEGS, unit

INK, JET, COAL, SLATE, STEEL, STEEL2, LIP, ASH = (8, 5, 15), (18, 12, 32), (31, 21, 54), (46, 31, 80), (66, 44, 112), (92, 62, 150), (138, 104, 196), (188, 164, 226)
BLOOD, WINE, RED, FIRE, GLOW = (44, 14, 82), (66, 26, 112), (94, 44, 150), (132, 78, 186), (186, 144, 222)      # (all of it violet: from the dye to the light)
MATS = {"back": (INK, INK, JET, COAL, SLATE), "scale": (INK, JET, COAL, STEEL, LIP), "flank": (INK, JET, SLATE, STEEL2, LIP), "skin": (INK, INK, JET, COAL, SLATE), "band": (JET, SLATE, STEEL, STEEL2, LIP), "plate": (INK, JET, COAL, STEEL, LIP),
        "belly": (JET, COAL, SLATE, STEEL2, LIP), "root": (INK, INK, JET, COAL, SLATE), "ice": (JET, SLATE, STEEL, STEEL2, LIP), "foam": (WINE, RED, FIRE, GLOW, GLOW), "horn": ((70, 60, 84), (112, 100, 128), (156, 144, 170), (196, 186, 206), (226, 218, 232)),
        "gold": (BLOOD, BLOOD, WINE, RED, RED), "eye": (FIRE, GLOW, (226, 184, 255), (240, 214, 255), (250, 238, 255)), "iris": (RED, (122, 62, 184), (150, 92, 212), (186, 134, 232), (212, 170, 246)), "ember": (BLOOD, WINE, (92, 30, 158), RED, RED), "pupil": (INK,) * 5,
        "mouth": ((36, 8, 52), (56, 12, 78), (80, 20, 106), (104, 30, 132), (104, 30, 132)), "tongue": (WINE, RED, (132, 48, 196), FIRE, FIRE), "tooth": ((160, 152, 172), (204, 198, 212), (228, 224, 234), (242, 239, 246), (242, 239, 246))}
assert list(MATS) == list(D.MATS) or set(MATS) == set(D.MATS), set(MATS) ^ set(D.MATS)
D.MATS.clear(); D.MATS.update(MATS); D.ORDER = list(MATS); D.NAME = "black_dragon"; D.LIT = ("eye", "iris"); D.PALEMATS = ("horn", "tooth")
for k, v in dict(NAVY=INK, DEEP=JET, COBALT=COAL, ROYAL=SLATE, AZ=COAL, AZ2=STEEL, SKY=STEEL2, CY=STEEL2, ICE=LIP, PAPER=ASH, CREAM=LIP, GOLDD=BLOOD, GOLD=WINE, GOLDL=RED, SUN=FIRE).items(): setattr(A, k, v)
A.HAIR = ("root", "root", "root", "ice", "ice", "foam")

def hide(z, q, arc):
    """Its hide at `z` down its length and `arc` round it: great plates of black glass, each lapping the next toward the tail, a cold light along the lip of each, chipped here and
    there; and low on its sides, in the seams, the violet of what is under them."""
    z, q, arc = np.broadcast_arrays(np.asarray(z, float), q, arc); W, L = 7.0, 9.0; row = np.floor(arc / W); u = np.mod(z + (row % 2) * L / 2, L); v = np.abs(np.mod(arc, W) / W - 0.5) * 2; cell = np.floor((z + (row % 2) * L / 2) / L); r = np.mod(np.sin(row * 12.9 + cell * 78.2) * 43758.5, 1)
    e = L - 0.2 - u - 3.2 * v ** 1.8; deep = e < 0; e = np.where(deep, e + 3.4, e)                 # (how far before the plate's rear edge; past it, the next one, in its shade)
    tone = np.array([JET, COAL, SLATE, COAL], float)[(r * 4).astype(int)]; img = tone.copy(); img[(e > 4.6) & (e < 5.4) & (r > 0.4)] = STEEL; img[np.abs(v) < 0.10] = STEEL; img[e < 1.9] = STEEL; img[e < 0.95] = np.where((r > 0.45)[e < 0.95][:, None], np.array(LIP, float), np.array(STEEL2, float)); img[deep] = INK
    red = np.exp(-((q - 0.66) / 0.17) ** 2) * (0.55 + 0.45 * np.sin(z * 0.11)); hot = deep & (red > 0.34); img[hot] = WINE; img[hot & (red > 0.62)] = RED; img[hot & (red > 0.80) & (e > 2.0)] = FIRE; return img
A.water = hide

def blades(i, b, z, w, h, R):
    """Down its back, for a comb, blades: one to a joint, long and short by turns, each swept to the tail and thinned to an edge."""
    c = bone(f"crest{i}", b, (0, h * 0.46, z + 2)); k = (0.62 + 0.55 * R / 11) * min(1, 0.40 + i * 0.12) * min(1, (SEGS - i) / 6 + 0.3) * (1.12 if i % 3 == 0 else 0.74 if i % 3 == 1 else 0.88); p = np.array([0, h * 0.40, z + 1.0]); d = unit((0, 0.80, 0.60)); n = 7
    for j in range(n):
        f = j / (n - 1); l = 5.3 * k; d = unit(d + np.array([0, -0.055, 0.085]) * (1 + f)); F = frame_of(d, unit(np.cross((1, 0, 0), d))); W = (9.6 * (1 - f) ** 0.8 + 1.0) * k; m = p + d * l / 2
        box(c, m, (W, (2.9 - 2.1 * f) * k, l * 1.24), F, "back"); box(c, m - F @ [W * 0.42, 0, 0], (max(0.7, W * 0.20), (1.7 - 1.0 * f) * k, l * 1.24), F, "band" if f < 0.85 else "horn")
        if j < 3: box(c, m, (W * 0.34, (3.5 - 2.1 * f) * k, l * 0.8), F, "gold")
        p = p + d * l
    for sg in (1, -1):                                               # (a lesser pair beside it, laid flat along the plates)
        e = np.array([w * 0.30, h * 0.30, z + SEG * 0.4]); chain(b, e, (0.52, 0.34, 0.80), (0, 1, 0), (4.4 * k, 3.8 * k, 2.4 * k, 1.0 * k), (2.0, 1.7, 1.2, 0.8), (5 * k,) * 4, 0, -8, ("back", "back", "band", "horn"), 0.2, sg)
A.comb = blades
_head = A.head
def head():
    _head(); H = "head"
    def side(sg, n):
        A_ = f"horn{n}"; BONES[A_]["cubes"].clear(); am = ("back", "back", "back", "band", "band", "horn", "horn", "horn"); box(A_, (4.8, 9.4, 1.8), (6.4, 3.6, 6.4), pitch(24), "gold", sg)
        rod(A_, [(4.6, 8.2, 1), (7.6, 15.5, 6), (12.0, 20.5, 16), (15.6, 22.0, 30), (16.6, 25.0, 45), (13.8, 32.0, 59), (9.6, 41.0, 66)], 16, (5.6, 0.9), (5.0, 0.9), (1, 0, 0), am + ("horn",) * 8, 0.32, sg)
        rod(A_, [(8.6, 16.0, 7), (12.0, 23.0, 8.0), (13.6, 29.0, 14), (12.6, 35.0, 22)], 7, (3.4, 0.8), (3.4, 0.8), (1, 0, 0), ("back", "back", "band", "horn", "horn", "horn", "horn"), 0.32, sg)
        for q, (z, s) in enumerate(((20, 1.0), (29, 0.8), (38, 0.6))): chain(A_, (14.4 + 0.5 * q, 21.4 + 1.1 * q, z), (0.55, 0.42, 0.72), (0, 1, 0), (2.6 * s, 2.0 * s, 1.0 * s), (2.4 * s, 1.8 * s, 0.9 * s), (4.2 * s,) * 3, 0, -10, ("band", "horn", "horn"), 0.2, sg)
        rod(H, [(7.4, 1.6, 2), (12.4, 0.4, 8), (17.6, 1.6, 18), (19.6, 6.0, 28), (18.6, 11.6, 35)], 9, (4.4, 0.9), (4.2, 0.9), (0, 1, 0), ("back", "back", "back", "band", "band", "horn", "horn", "horn", "horn"), 0.32, sg)      # the second pair, at the jaw
        for q in range(4): chain(H, (7.2 + 0.5 * q, -1.6 + 1.0 * q, 6.0 - 4.6 * q), (0.84, -0.12, 0.60), (0, 1, 0), (2.8, 2.2, 1.0), (2.2, 1.7, 0.9), (3.6 - 0.4 * q,) * 3, 0, -10, ("back", "band", "horn"), 0.2, sg)      # and thorns before it, along the cheek
    sides2(side)
A.head = head
_assemble = D.assemble
def assemble():
    """And what the Azure Dragon wears of foam or gold, told over: claws and horns end in bone, the whiskers are black and only their ends burn, the pearl is a coal."""
    _assemble()
    for n, b in BONES.items():
        for c in b["cubes"]:
            if n.startswith("claw") and c["mat"] == "foam": c["mat"] = "horn"
            if n.startswith("pearl") and c["mat"] != "eye": c["mat"] = "eye"
            elif n.startswith("pearl"): c["mat"] = "iris" if c["s"].min() > 3.5 and c["s"].max() > 7 else "ember"
            if n.startswith("whisker"): c["mat"] = "foam" if n.endswith("3") else "ice" if n.endswith("2") else "band"
        if n == "head": [c.update(mat="horn") for c in b["cubes"] if c["mat"] == "foam"]
    return BONES
D.assemble = assemble
build = D.build

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--write": print("black_dragon", D.write(sys.argv[2])); sys.exit(0)
    A.preview(sys.argv[1]); print(D.build.cubes, "cubes,", len(BONES), "bones")
