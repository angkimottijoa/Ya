"""The boss book's pictures: every boss of the Line Age pack drawn from its own model, small and in dots, with an ink edge; and its shadow for one not met yet.
    python3 tools/portraits.py <Arcania rp, built> [out sheet.png] [key ...]      -> arcania/add/rp/textures/bwc/<key>.png (96), <key>_x.png (48)"""
import json, math, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
import geoview as V
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, "arcania/add/rp/textures/bwc"); N = 96
NECK = ("cheongryong", "hwangryong", "heukryong"); VIEW = {}                                                 # key: (yaw, pitch) where the usual three quarters do not show it well
def idle(rp, d):
    """How it stands: the first moment of its idle."""
    an = d.get("animations", {}); name = next((an[k] for k in ("idle", "stand", "idle1", "fly") if k in an), None) or next((v for k, v in an.items() if "idle" in k and str(v).startswith("animation.")), None)
    return ANIM.get(name)
ANIM = {}; G = E = None
def first(v):
    if isinstance(v, dict):
        k = min((k for k in v if re.match(r"^-?[\d.]+$", k)), key=float, default=None); v = v[k] if k is not None else v.get("post", v.get("pre", 0)); v = v.get("post", v.get("pre", 0)) if isinstance(v, dict) else v
    v = v if isinstance(v, list) else [v] * 3
    return [float(x) if isinstance(x, (int, float)) else 0.0 for x in v]
def load(rp):
    global G, E; import glob, joints; G, E = V.pack(rp)
    for f in glob.glob(rp + "/animations/**/*.json", recursive=True):
        try: ANIM.update(joints.load(f).get("animations", {}))
        except Exception: pass
def one(a):
    rp, key = a; global G
    if G is None: load(rp)
    d = E["rpg:" + key]; an = idle(rp, d) or {}; bones = an.get("bones", {}); pose = {b: first(c["rotation"]) for b, c in bones.items() if "rotation" in c}; pos = {b: first(c["position"]) for b, c in bones.items() if "position" in c}
    yaw, pitch = VIEW.get(key, (32, 10)); k = dict(size=(N * 2, N * 2), yaw=yaw, pitch=pitch, pose=pose, pos=pos)
    if key in NECK:                                       # the dragons: all wings and tail from any side, so the neck and the head alone, raised
        g = G[d["geometry"].get("default")]; ch = {}; [ch.setdefault(b.get("parent"), []).append(b["name"]) for b in g["bones"]]; sub = lambda n: [n] + [x for c in ch.get(n, []) for x in sub(c)]; keep = set(sub("neck_a")); q = V.quads(g, {"neck_a": (-40, 0, 0), "neck_b": (-15, 0, 0), "neck_c": (25, 0, 0), "head": (30, 0, 0)}, {}, [b["name"] for b in g["bones"] if b["name"] not in keep]); e = g["description"]
        shot = lambda c: V.shot(*q, V.picture(rp, d), (e["texture_width"], e["texture_height"]), size=(N * 2, N * 2), yaw=48, pitch=8, back=c)
    else: shot = lambda c: V.of(rp, G, d, back=c, **{**k, "pose": dict(pose), "pos": dict(pos)})
    b, w = (np.asarray(shot(c).convert("RGB"), float) / 255 for c in ((0, 0, 0), (255, 255, 255)))
    al = 1 - (w - b).mean(2).clip(0, 1); rgb = np.where(al[..., None] > .02, b / np.maximum(al[..., None], .02), 0).clip(0, 1); im = Image.fromarray((np.dstack([rgb, al]) * 255).astype("uint8"), "RGBA"); bb = im.getbbox()
    if not bb: return key, None
    im = im.crop(bb); s = (N - 6) / max(im.size); im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS); o = Image.new("RGBA", (N, N)); o.alpha_composite(im, ((N - im.width) // 2, N - 3 - im.height if im.height > N * .6 else (N - im.height) // 2 + 6))
    a = np.asarray(o, float) / 255; hard = a[..., 3] > .45; g = hard.copy()
    for y, x in ((0, 1), (0, -1), (1, 0), (-1, 0)): g |= np.roll(hard, (y, x), (0, 1))
    c = a[..., :3] / 1; c = (c - .5) * 1.12 + .53; lum = c.mean(2, keepdims=True); c = lum + (c - lum) * 1.12; out = np.zeros((N, N, 4)); out[g] = (.16, .11, .09, 1); out[hard, :3] = c[hard].clip(0, 1)
    Image.fromarray((out * 255).astype("uint8"), "RGBA").save(os.path.join(OUT, key + ".png"), optimize=True)
    x = Image.fromarray((g * 255).astype("uint8")).resize((48, 48), Image.BOX); x = np.asarray(x) > 120; q = np.zeros((48, 48, 4), "uint8"); q[x] = (74, 60, 50, 255); Image.fromarray(q, "RGBA").save(os.path.join(OUT, key + "_x.png"), optimize=True); return key, 1
def keys():
    t = open(os.path.join(sys.argv[1], "../bp/scripts/mat_table.js"), encoding="utf-8").read(); i = t.index("BOSSES = ") + 9; B = json.JSONDecoder().raw_decode(t[i:])[0]; return sorted(B, key=lambda k: B[k]["lv"])
if __name__ == "__main__":
    rp = sys.argv[1]; os.makedirs(OUT, exist_ok=True); ks = sys.argv[3:] or keys()
    with ProcessPoolExecutor(2) as ex: print([k for k, r in ex.map(one, [(rp, k) for k in ks]) if r is None])
    if len(sys.argv) > 2:
        W = 11; s = Image.new("RGB", (W * 130, math.ceil(len(ks) / W) * 130), (226, 212, 184)); [s.paste(im, (i % W * 130 + 2, i // W * 130 + 2), im) for i, k in enumerate(ks) for im in [Image.open(os.path.join(OUT, k + ".png")).resize((126, 126), 0)]]; s.save(sys.argv[2])
