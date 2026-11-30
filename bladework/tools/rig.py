"""Player rig shared by the geometry generator, the pose solver and the preview renderer.
Bone layout follows the vanilla humanoid (root > waist > body > head/arms, legs under root), with each
limb split in two so elbows and knees can bend. Coordinates are Bedrock model units (1/16 block)."""
import numpy as np

# name: (parent, pivot, [(origin, size, uv, inflate)], extra)
def limb(name, parent, pivot, x0, uv, sleeve_uv, sleeve, lower, lower_pivot, mirror=False):
    top = pivot[1] if "Leg" in name else 24
    ex = {"mirror": True} if mirror else {}
    return {
        name: (parent, pivot, [((x0, top - 6, -2), (4, 6, 4), uv, 0)], ex),
        sleeve: (name, pivot, [((x0, top - 6, -2), (4, 6, 4), sleeve_uv, 0.25)], {}),
        lower: (name, lower_pivot, [((x0, top - 12, -2), (4, 6, 4), (uv[0], uv[1] + 6), 0)], ex),
        lower + "Sleeve": (lower, lower_pivot, [((x0, top - 12, -2), (4, 6, 4), (sleeve_uv[0], sleeve_uv[1] + 6), 0.25)], {}),
    }

BONES = {
    "bw_fp": (None, (0, 24, 0), [], {}),          # only moved in first person, to bring the body under the camera
    "root": ("bw_fp", (0, 0, 0), [], {}),
    "waist": ("root", (0, 12, 0), [], {}),
    "body": ("waist", (0, 24, 0), [((-4, 12, -2), (8, 12, 4), (16, 16), 0)], {}),
    "jacket": ("body", (0, 24, 0), [((-4, 12, -2), (8, 12, 4), (16, 32), 0.25)], {}),
    "head": ("body", (0, 24, 0), [((-4, 24, -4), (8, 8, 8), (0, 0), 0)], {}),
    "hat": ("head", (0, 24, 0), [((-4, 24, -4), (8, 8, 8), (32, 0), 0.5)], {}),
    "cape": ("body", (0, 24, -3), [], {}),
}
BONES.update(limb("rightArm", "body", (-5, 22, 0), -8, (40, 16), (40, 32), "rightSleeve", "rightForearm", (-6, 18, 0)))
BONES.update(limb("leftArm", "body", (5, 22, 0), 4, (32, 48), (48, 48), "leftSleeve", "leftForearm", (6, 18, 0)))
BONES.update(limb("rightLeg", "root", (-1.9, 12, 0), -3.9, (0, 16), (0, 32), "rightPants", "rightShin", (-1.9, 6, 0)))
BONES.update(limb("leftLeg", "root", (1.9, 12, 0), -0.1, (16, 48), (0, 48), "leftPants", "leftShin", (1.9, 6, 0), mirror=True))
BONES["rightItem"] = ("rightForearm", (-6, 15, 1), [], {"locators": {"lead_hold": [-6, 15, 1]}})
BONES["leftItem"] = ("leftForearm", (6, 15, 1), [], {})

def geometry(identifier):
    bones = []
    for name, (parent, pivot, cubes, extra) in BONES.items():
        b = {"name": name, "pivot": list(pivot)}
        if parent: b["parent"] = parent
        if cubes:
            b["cubes"] = [dict({"origin": list(o), "size": list(s), "uv": list(uv)}, **({"inflate": inf} if inf else {}))
                          for o, s, uv, inf in cubes]
        b.update(extra); bones.append(b)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": 64, "texture_height": 64,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}

# ---- forward kinematics (right-handed space: +x = the player's right, +y up, facing -z) ----
def _rot(rx, ry, rz):
    x, y, z = np.radians([-rx, -ry, rz])
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx
def _mat(R, t):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M
flip = lambda v: np.array([-v[0], v[1], v[2]], float)

def fk(pose):
    """pose: {bone: [rx,ry,rz]} plus optional 'root_pos'. Returns {bone: 4x4 world matrix}."""
    out = {}
    def world(name):
        if name in out: return out[name]
        parent, pivot, _, _ = BONES[name]
        p = flip(pivot)
        pos = flip(pose.get("root_pos", (0, 0, 0))) if name == "root" else np.zeros(3)
        M = _mat(np.eye(3), p + pos) @ _mat(_rot(*pose.get(name, (0, 0, 0))), np.zeros(3)) @ _mat(np.eye(3), -p)
        out[name] = (world(parent) @ M) if parent else M
        return out[name]
    for n in BONES: world(n)
    return out
def point(mats, bone, p):
    return (mats[bone] @ np.append(flip(p), 1.0))[:3]
FEET = [("rightShin", (-3.9 + dx, 0, dz)) for dx in (0, 4) for dz in (-2, 2)] + \
       [("leftShin", (-0.1 + dx, 0, dz)) for dx in (0, 4) for dz in (-2, 2)]
def ground(pose):
    """Root height that puts the lowest foot corner on the floor."""
    q = dict(pose); q["root_pos"] = (0, 0, 0)
    m = fk(q)
    return -min(point(m, b, p)[1] for b, p in FEET)
