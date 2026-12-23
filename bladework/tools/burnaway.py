"""How the Vermilion Bird's models go (주작이 사라지는 법): they do not shrink, they burn away. For each model six more pictures of its skin are painted,
the fire further in on every one: from the ends of the feathers toward the heart, behind a white-hot edge with a scorched band before it, ragged,
cube by cube. The render controller turns from one to the next by variable.burn (0 whole .. 1 gone): for the models that live out one
animation it is read off their age (WHEN), for the birds it is a property the script sets (bw:burn).
"""
import numpy as np
from PIL import Image

STAGES = 6
WHEN = {"ember_seal": (2.55, 3.35), "ember_bloom": (1.45, 2.5), "ember_vortex": (1.2, 1.85), "ember_plumes": (0.9, 1.55), "flame_plumes": (0.9, 1.55), "flame_vortex": (1.2, 1.72), "tiger_axe": (1.75, 2.4), "tiger_fissure": (1.55, 2.25), "sea_crown": (1.0, 1.85), "tiger_maw": (0.95, 1.55), "tiger_gale": (0.85, 1.45), "ember_crown": (1.1, 1.85), "ember_spire": (0.85, 1.55), "tiger_crag": (0.95, 1.55)}      # (seconds: from when, to when)
BIRDS = ("phoenix", "phoenix_chick")
HOT = ((0.02, (255, 252, 230)), (0.065, (255, 226, 120)), (0.12, (255, 150, 34)), (0.17, (206, 40, 14)), (0.24, (74, 12, 12)))
SPRAY = ((0.03, (255, 255, 255)), (0.08, (222, 243, 253)), (0.13, (150, 206, 242)), (0.18, (60, 140, 226)))      # (the sea's: it goes to foam)
GILT = ((0.02, (255, 255, 255)), (0.06, (255, 240, 190)), (0.10, (240, 186, 80)), (0.15, (150, 158, 184)), (0.2, (34, 38, 58)))      # (the White Tiger's: it goes to gold dust, not fire)

def expr(name): return "variable.burn = query.property('bw:burn');" if name in BIRDS else "variable.burn = math.clamp((query.life_time - %.2f) / %.2f, 0, 1);" % (WHEN[name][0], WHEN[name][1] - WHEN[name][0])

def order(name, V):
    """What burns first (0) and last (1), by where it stands."""
    lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2
    if name in BIRDS: c = np.array([mid[0], lo[1] + (hi[1] - lo[1]) * 0.5, mid[2]]); d = -np.linalg.norm((V - c) * [1, 0.8, 0.8], axis=1)
    elif name == "ember_seal": d = -np.hypot(V[:, 0], V[:, 2])
    else: d = -V[:, 1] - 0.35 * np.hypot(V[:, 0], V[:, 2])
    r = np.argsort(np.argsort(d)); return r / max(1, len(d) - 1)

def stages(name, tex, V, UV, Q):
    """The six pictures. V, UV, Q: every face of the model as it stands (spectacle3d.posed), its texture coordinates in dots."""
    T = np.asarray(tex.convert("RGBA")); H, W = T.shape[:2]; k = 2 if W > 512 or H > 512 else 1; Q = np.asarray(Q); U = UV[Q]; mid = V[Q].mean(1); o = order(name, mid); g = np.random.default_rng(len(Q)); thr = np.ones((H, W)); a = np.floor(U.min(1) + 0.02).astype(int); b = np.ceil(U.max(1) - 0.02).astype(int); own = g.random(len(Q))
    for (x0, y0), (x1, y1), oo, w in zip(a, b, o, own): thr[y0:y1, x0:x1] = 0.72 * oo + 0.10 * w                    # (each face its turn)
    n = np.kron(g.random((H // 2 + 1, W // 2 + 1)), np.ones((2, 2)))[:H, :W]; thr = thr + 0.18 * n; out = []                                                                     # (and ragged within it)
    for s in range(1, STAGES + 1):
        p = s / (STAGES + 0.35) * 1.04; d = thr - p; im = T.copy(); on = im[..., 3] > 0; was = 9
        for lim, col in reversed(GILT if name.startswith("tiger") else SPRAY if name.startswith("sea") else HOT): im[(d < lim) & on, :3] = col
        im[d < 0, 3] = 0
        if k == 2:                                                   # (half as fine: it is seen for a tenth of a second)
            h = im[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2, 4).transpose(0, 2, 1, 3, 4).reshape(H // 2, W // 2, 4, 4); pick = h[..., 3].argmax(2); im = np.take_along_axis(h, pick[..., None, None], 2)[:, :, 0]
        out.append(Image.fromarray(im, "RGBA"))
    return out

def controller():
    names = ["Texture.default"] + [f"Texture.b{i}" for i in range(1, STAGES + 1)]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.burning": {"arrays": {"textures": {"Array.burn": names}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.burn[math.clamp(math.floor(variable.burn * {STAGES + 0.99}), 0, {STAGES})]"], "ignore_lighting": True}}}
