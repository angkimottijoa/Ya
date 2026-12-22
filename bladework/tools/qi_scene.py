"""What a sword qi looks like in play, offline: the particles the test drew (QI_DUMP=dump.json node p7_qi.mjs) shown as the
game would show them - every blow of a chain, a row per qi, some moments of each blow. An approximation: the player is a plain figure.

    python3 tools/qi_scene.py dump.json out.png [--fp] [--every=2] name ...
"""
import json, math, sys
import numpy as np
from multiprocessing import Pool
from PIL import Image
import qiart, qiwarp

W, H = 330, 230
FP = "--fp" in sys.argv
MOMENTS = (1, 3, 5, 9, 13) if "--long" in sys.argv else (2, 5, 9)          # ticks after the blow's first picture


def nz(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)


def camera():                                                             # (the player stands at 0, looking along +z; the right hand is -x)
    if FP: return np.array([0, 1.62, 0.0]), nz([0, -0.12, 1])
    return np.array([-1.5, 3.0, -4.4]), nz([0.25, -0.27, 1])


def basis():
    e, f = camera(); r = nz(np.cross(f, [0, 1, 0])); return e, f, r, np.cross(r, f)


def rays():
    e, f, r, u = basis(); t = math.tan(math.radians(35)); y, x = np.mgrid[0:H, 0:W]
    return f + r * ((x + 0.5 - W / 2) / (H / 2) * t)[..., None] + u * ((H / 2 - y - 0.5) / (H / 2) * t)[..., None]


def state(x, T):
    """Position, size factor, rotation of particle x, T seconds old (small steps: speed, acceleration, drag)."""
    v = x["v"]
    if "qp_" in x["id"]:
        pc = piece_of(x["id"]); v = dict(v, mx=v["dx"], my=v["dy"], mz=v["dz"], ax=0, ay=-pc["gravity"], az=0, drag=pc["drag"], rot=0, rate=pc["spin"], hold=0, grow=0, swell=0)
    p = np.array([x["at"]["x"], x["at"]["y"], x["at"]["z"]], float); vel = nz([v["mx"], v["my"], v["mz"]]) * v["speed"]
    acc = np.array([v["ax"], v["ay"], v["az"]]); dt = 1 / 100
    for _ in range(int(T / dt)): vel = vel + (acc - v["drag"] * vel) * dt; p = p + vel * dt
    rot = v["rot"] + (v["rate"] * T if v["hold"] < 1e-3 else v["rate"] / v["hold"] * (1 - math.exp(-v["hold"] * T)))
    e = min(1, T * 6); return p, 1 - v["grow"] * (1 - e) ** 3, rot


def piece_of(pid): q, n = pid[6:-1].rsplit("_", 1) if pid[6:-1].rsplit("_", 1)[0] in qiart.PIECES else pid[6:-1].split("_", 1); return next(pc for pc in qiart.PIECES[q] if pc["name"] == n)


TEX = {}
def frames(pid):
    if pid not in TEX:
        n = pid[3:]
        if n.startswith("qa_"):
            base, sh = n[3:].rsplit("_", 1); nm, vr = base[:-1], int(base[-1]); b = qiwarp.bend(qiart.QI[nm], qiart.render(nm)[vr])
            for s in b: TEX[f"bw:qa_{base}_{s}"] = [qiwarp.premul(f) for f in b[s]]
        elif n.startswith("qp_"): TEX[pid] = [qiwarp.premul(f) for f in qiart.render_piece(piece_of(pid))[int(n[-1])]]
        else: TEX[pid] = [qiwarp.premul(f) for f in qiart.render(n[3:-1])[int(n[-1])]]
    return TEX[pid]


def scene(pics, t, R):
    e, f, r, u = basis(); img = np.zeros((H, W, 3)); dy = R[..., 1]
    sky = np.array([0.55, 0.62, 0.70]); img[:] = sky
    g = dy < -1e-3; d = np.where(g, -e[1] / np.where(g, dy, -1), 1e9); gx, gz = e[0] + R[..., 0] * d, e[2] + R[..., 2] * d
    chk = ((np.floor(gx) + np.floor(gz)) % 2)[..., None]; fade = np.clip(d / 40, 0, 1)[..., None]
    img = np.where(g[..., None], (np.array([0.40, 0.33, 0.29]) + 0.09 * chk) * (1 - fade) + sky * fade, img)
    layers = []
    def quad(c, ax, ay, sx, sy, tex, tint=1.0, depth=None):
        n = np.cross(ax, ay); den = R @ n; k = np.dot(c - e, n) / np.where(np.abs(den) < 1e-6, 1e-6, den); P = e + R * k[..., None] - c
        layers.append((np.linalg.norm(c - e), k, (P @ ax / sx + 1) / 2, (1 - P @ ay / sy) / 2, tex, tint))
    if not FP:                                                             # the swordsman
        for (x, y, w, h, col) in ((0, 1.72, .24, .24, (.75, .58, .45)), (0, 1.12, .27, .37, (.25, .33, .5)), (-.36, 1.12, .1, .37, (.75, .58, .45)), (.36, 1.12, .1, .37, (.75, .58, .45)), (0, .38, .24, .38, (.2, .2, .26))):
            tx = np.ones((4, 4, 4)); tx[..., :3] = col; quad(np.array([x, y, 0.0]), np.array([1.0, 0, 0]) * -1, np.array([0, 1.0, 0]), w, h, tx)
    for x in pics:
        T = (t - x["t"]) / 20 + 0.02; v = x["v"]
        if T < 0 or T > v["life"]: continue
        fr = frames(x["id"]); tex = fr[min(len(fr) - 1, int(T / v["life"] * len(fr)))]; p, op, rot = state(x, T); D = nz([v["dx"], v["dy"], v["dz"]])
        if x["id"].endswith(("_arc", "_ring")):
            a = nz(np.cross([0, 1, 0], D) if abs(D[1]) < 0.9999 else [0, 0, 1.0]); b = np.cross(D, a); q = math.radians(rot)
            a, b = a * math.cos(q) + b * math.sin(q), b * math.cos(q) - a * math.sin(q); s = v["size"] * op + v["swell"] * T; quad(p, a, b, s, s, tex, v.get("c", 1))
        elif "qp_" in x["id"] and piece_of(x["id"])["face"] != "dir":
            q = math.radians(rot); s = v["size"] * 0.5; quad(p, r * math.cos(q) + u * math.sin(q), u * math.cos(q) - r * math.sin(q), s, s * tex.shape[0] / tex.shape[1], tex)
        else:
            n = nz(e - p); b = nz(np.cross(n, D)); s = v["size"]; h, w = tex.shape[:2]
            if b[1] < 0: b = -b
            half = s * op if x["id"].endswith("_lance") else s * 0.5
            quad(p, D, b, half, (s if x["id"].endswith("_lance") else s * 0.5) * h / w, tex)
    for _, k, U, V, tex, tint in sorted(layers, key=lambda l: -l[0]):
        m = (k > 0.1) & (U > 0) & (U < 1) & (V > 0) & (V < 1)
        if m.any(): s = qiwarp.sample(tex, U[m], V[m]); img[m] = s[:, :3] * tint + img[m] * (1 - s[:, 3:])
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def row(a):
    name, d = a; R = rays(); out = []
    for b in d["blows"]:
        mine = [x for x in d["pics"] if b["t0"] <= x["t"] < b["t0"] + 20 and "qp_" not in x["id"]]; t0 = min([x["t"] for x in mine] or [b["t0"]])
        if ("--skill" in sys.argv) != bool(b.get("skill")): continue
        out += [scene(d["pics"], t0 + m, R) for m in ((0, 4, 8, 12, 16, 20, 25, 30, 36) if b.get("skill") else MOMENTS)]
    return np.concatenate(out, 1)


if __name__ == "__main__":
    qiart.load(); a = [x for x in sys.argv[1:] if not x.startswith("--")]; D = json.load(open(a[0]))
    with Pool() as p: rows = p.map(row, [(n, D[n]) for n in a[2:]], chunksize=1)
    w = max(r.shape[1] for r in rows); Image.fromarray(np.concatenate([np.pad(r, ((0, 6), (0, w - r.shape[1]), (0, 0))) for r in rows], 0)).save(a[1])
