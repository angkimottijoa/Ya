"""Renders poses of the rig to PNG contact sheets so animations can be checked without the game."""
import numpy as np
from PIL import Image, ImageDraw
from rig import BONES, fk, flip

COL = {"head": (214, 164, 124), "body": (40, 150, 150), "rightArm": (200, 150, 112), "rightForearm": (222, 172, 132),
       "leftArm": (170, 125, 95), "leftForearm": (190, 145, 110), "rightLeg": (62, 72, 170), "rightShin": (82, 92, 195),
       "leftLeg": (45, 52, 130), "leftShin": (60, 68, 150)}
ITEM = [((-6.5, 14.5, -15), (1, 1, 17), (235, 235, 245)), ((-7.5, 14, -1.5), (3, 2, 1), (150, 110, 50)),
        ((-6.5, 14.5, -17), (1, 1, 2), (230, 60, 60))]
FACES = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
         ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]

def boxes(pose, weapon=True, two=False):
    m = fk(pose); out = []
    def add(bone, o, s, col):
        o, s = np.array(o, float), np.array(s, float)
        corners = [flip(o + s * np.array([i, j, k])) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        out.append(([(m[bone] @ np.append(c, 1))[:3] for c in corners], m[bone][:3, :3], col))
    for name, (_, _, cubes, _) in BONES.items():
        if name in COL:
            for o, s, _, _ in cubes: add(name, o, s, COL[name])
    if weapon:
        for o, s, c in ITEM: add("rightItem", o, s, c)
    return out

def draw(d, pose, ox, oy, cam, scale=3.0, weapon=True):
    c = np.array(cam, float); c /= np.linalg.norm(c); fwd = -c
    right = np.cross(fwd, (0, 1, 0)); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    polys = []
    for corners, R, col in boxes(pose, weapon):
        for idx, n in FACES:
            wn = R @ flip(n)
            pts = [corners[i] for i in idx]
            if np.dot(wn, fwd) >= 0: continue
            shade = 0.55 + 0.45 * max(0, np.dot(wn, np.array([0.3, 0.8, -0.5]) / 0.99))
            depth = np.mean([np.dot(p, fwd) for p in pts])
            polys.append((depth, [(ox + np.dot(p, right) * scale, oy - np.dot(p, up) * scale) for p in pts],
                          tuple(int(v * shade) for v in col)))
    for _, pts, col in sorted(polys, key=lambda t: -t[0]):
        d.polygon(pts, fill=col, outline=(20, 20, 25))

VIEWS = [(0.7, 0.35, -1.0), (1.0, 0.15, 0.05)]
def sheet(path, rows, cell=(150, 150)):
    """rows: [(label, [pose, ...])] - each pose drawn from a front 3/4 view and a right-side view."""
    cols = max(len(r[1]) for r in rows)
    W, H = cols * cell[0], len(rows) * cell[1] * 2
    img = Image.new("RGB", (W, H), (48, 50, 58)); d = ImageDraw.Draw(img)
    for r, (label, poses) in enumerate(rows):
        for v, cam in enumerate(VIEWS):
            y = (r * 2 + v) * cell[1]
            d.line([(0, y + cell[1] - 14), (W, y + cell[1] - 14)], fill=(90, 92, 100))
            for i, p in enumerate(poses):
                draw(d, p, i * cell[0] + cell[0] / 2, y + cell[1] - 14, cam)
        d.text((4, r * 2 * cell[1] + 3), label, fill=(255, 230, 120))
    img.save(path)
