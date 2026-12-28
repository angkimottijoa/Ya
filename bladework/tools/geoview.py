"""Pictures of any Bedrock model with its own texture, off the game: every boss and mob of the Line Age pack, or one just made (tools/boss_art.py), in any pose.

    python3 tools/geoview.py RP out.png rpg:kraken rpg:imugi ...        a sheet, one cell to an entity"""
import glob, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import joints
from rig import _rot, _mat, flip
CORN = {"north": ((1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)), "east": ((0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)),
        "west": ((1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)), "up": ((1, 1, 1), (0, 1, 1), (0, 1, 0), (1, 1, 0)), "down": ((1, 0, 0), (0, 0, 0), (0, 0, 1), (1, 0, 1))}
# (u v, then clockwise round the face as it is seen; x here is the file's, turned about below)
LIT = {"up": 1.0, "north": 0.9, "south": 0.82, "east": 0.72, "west": 0.72, "down": 0.55}

def world(bones, pose=None, pos=None):
    B = {b["name"]: b for b in bones}; out = {}; pose = pose or {}; pos = pos or {}
    def w(n):
        if n in out: return out[n]
        b = B[n]; p = flip(b.get("pivot", (0, 0, 0))); r = np.array(b.get("rotation", (0, 0, 0)), float) + np.array(pose.get(n, (0, 0, 0)), float)
        M = _mat(np.eye(3), p + flip(pos.get(n, (0, 0, 0)))) @ _mat(_rot(*r), np.zeros(3)) @ _mat(np.eye(3), -p); q = b.get("parent"); out[n] = (w(q) @ M) if q in B else M
        return out[n]
    for n in B: w(n)
    return out

def quads(geo, pose=None, pos=None, hide=()):
    """Every face: four corners (N 4 3), its picture's corners (N 4 2), how lit it is."""
    bones = geo["bones"]; Ms = world(bones, pose, pos); P, U, L = [], [], []
    for b in bones:
        if b["name"] in hide: continue
        for c in b.get("cubes", []):
            f = c.get("uv", [0, 0]); f = f if isinstance(f, dict) else joints.box_faces(c); o = np.array(c["origin"], float); s = np.array(c["size"], float); i = c.get("inflate") or b.get("inflate") or 0; o, s = o - i, s + 2 * i; M = Ms[b["name"]]
            if any(c.get("rotation", (0, 0, 0))): p = flip(c.get("pivot", o + s / 2)); M = M @ _mat(np.eye(3), p) @ _mat(_rot(*c["rotation"]), np.zeros(3)) @ _mat(np.eye(3), -p)
            for n, q in f.items():
                k = o + np.array(CORN[n], float) * s; h = np.concatenate([k * [-1, 1, 1], np.ones((4, 1))], 1); w = (M @ h.T).T[:, :3]; (u, v), (a, d) = q["uv"], q.get("uv_size", (1, 1)); P.append(w); U.append([(u, v), (u + a, v), (u + a, v + d), (u, v + d)])
                m = np.cross(w[1] - w[0], w[3] - w[0]); m = -m / (np.linalg.norm(m) + 1e-9); L.append(0.74 + 0.26 * m[1] - 0.10 * abs(m[0]))
    return np.array(P), np.array(U, float), np.clip(np.array(L), 0.42, 1)

def shot(P, U, L, tex, wh, yaw=30, pitch=12, size=(420, 420), fit=None, back=(203, 211, 214), lit=True, ss=2, centre=None, scale=None, glow=False):
    """`wh`: the measure the model gives its picture in. yaw: 0 = face to face with it."""
    a, b = math.radians(yaw), math.radians(pitch); Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    # the one who looks stands at -z: turned half about, so that nearer is greater
    H = np.array([[-1, 0, 0], [0, 1, 0], [0, 0, -1.0]]); R = Rx @ Ry @ H; T = np.asarray(tex.convert("RGBA"), float); th, tw = T.shape[:2]; q = P @ R.T; W, Hh = size[0] * ss, size[1] * ss
    if centre is None: lo, hi = q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0); c = (lo + hi) / 2
    else: c = R @ np.asarray(centre, float); lo = hi = c
    sc = (scale or 0.92 * min(size[0] / max(hi[0] - lo[0], 1), size[1] / max(hi[1] - lo[1], 1))) * ss
    sx = W / 2 + (q[..., 0] - c[0]) * sc; sy = Hh / 2 - (q[..., 1] - c[1]) * sc; sz = q[..., 2]; img = np.zeros((Hh, W, 3)); img[:] = back; Z = np.full((Hh, W), -1e9); uv = U / np.array(wh, float) * (tw, th)
    for i in np.argsort(-sz.mean(1)):
        x0, y0 = sx[i, 0], sy[i, 0]; ax, ay, bx, by = sx[i, 1] - x0, sy[i, 1] - y0, sx[i, 3] - x0, sy[i, 3] - y0; d = ax * by - ay * bx
        if abs(d) < 1e-6: continue
        xa, xb = max(0, int(sx[i].min())), min(W - 1, int(sx[i].max()) + 1); ya, yb = max(0, int(sy[i].min())), min(Hh - 1, int(sy[i].max()) + 1)
        if xa > xb or ya > yb: continue
        gx = np.arange(xa, xb + 1)[None] + 0.5 - x0; gy = np.arange(ya, yb + 1)[:, None] + 0.5 - y0; s = (gx * by - gy * bx) / d; t = (gy * ax - gx * ay) / d; z = sz[i, 0] + s * (sz[i, 1] - sz[i, 0]) + t * (sz[i, 3] - sz[i, 0])
        ok = (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1) & (z > Z[ya:yb + 1, xa:xb + 1])
        if not ok.any(): continue
        u = uv[i, 0, 0] + np.clip(s, 0.001, 0.999) * (uv[i, 1, 0] - uv[i, 0, 0]); v = uv[i, 0, 1] + np.clip(t, 0.001, 0.999) * (uv[i, 3, 1] - uv[i, 0, 1]); C = T[np.clip(v.astype(int), 0, th - 1), np.clip(u.astype(int), 0, tw - 1)]; ok &= C[..., 3] > 25
        k = L[i] if lit else 1; col = C[..., :3] * (k if not glow else np.where(C[..., 3:4] < 250, 1, k)); Z[ya:yb + 1, xa:xb + 1][ok] = z[ok]; img[ya:yb + 1, xa:xb + 1][ok] = col[ok]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize(size, Image.LANCZOS)

def pack(rp):
    G, E = {}, {}
    for f in glob.glob(rp + "/models/entity/**/*.json", recursive=True):
        try:
            for g in joints.load(f).get("minecraft:geometry", []): G[g["description"]["identifier"]] = g
        except ValueError: pass
    for f in glob.glob(rp + "/entity/**/*.json", recursive=True): d = joints.load(f)["minecraft:client_entity"]["description"]; E[d["identifier"]] = d
    return G, E
def picture(rp, d, key=None):
    t = d["textures"]; p = os.path.join(rp, t.get(key or "default", next(iter(t.values())))); p = next(q for q in (p + ".png", p + ".tga", p) if os.path.exists(q)); return Image.open(p)
def of(rp, G, d, **k):
    g = G[d["geometry"].get("default", next(iter(d["geometry"].values())))]; e = g["description"]; hide = [b["name"] for b in g["bones"] if b["name"].startswith("p2_")]; P, U, L = quads(g, k.pop("pose", None), k.pop("pos", None), hide); return shot(P, U, L, picture(rp, d), (e["texture_width"], e["texture_height"]), **k)
def label(im, s, size=17):
    f = next((p for p in glob.glob("/usr/share/fonts/**/*.tt[cf]", recursive=True) if "CJK" in p or "Nanum" in p), None); ImageDraw.Draw(im).text((6, 4), s, fill=(20, 24, 34), font=ImageFont.truetype(f, size) if f else None); return im
def cells(ims, cols):
    w, h = ims[0].size; o = Image.new("RGB", (w * cols, h * ((len(ims) + cols - 1) // cols)), (203, 211, 214)); [o.paste(im, (i % cols * w, i // cols * h)) for i, im in enumerate(ims)]; return o
if __name__ == "__main__":
    rp, out, ids = sys.argv[1], sys.argv[2], sys.argv[3:]; G, E = pack(rp); cells([label(of(rp, G, E[i], size=(330, 330)), i[4:]) for i in ids], 6).save(out)
