"""How the Vermilion Bird's models go (주작이 사라지는 법): they do not shrink, they burn away. For each model six more pictures of its skin are painted,
the fire further in on every one: from the ends of the feathers toward the heart, behind a white-hot edge with a scorched band before it, ragged,
cube by cube. The render controller turns from one to the next by variable.burn (0 whole .. 1 gone): for the models that live out one
animation it is read off their age (WHEN), for the birds it is a property the script sets (bw:burn).
"""
import numpy as np
from PIL import Image

STAGES = 6
WHEN = {"ember_seal": (2.55, 3.35), "ember_bloom": (1.45, 2.5), "ember_vortex": (1.2, 1.85), "ember_plumes": (0.9, 1.55), "flame_plumes": (0.9, 1.55), "flame_vortex": (1.2, 1.72), "tiger_axe": (1.75, 2.4), "tiger_fissure": (1.55, 2.25), "sea_crown": (1.0, 1.85), "tiger_maw": (0.95, 1.55), "tiger_gale": (0.85, 1.45), "ember_crown": (1.1, 1.85), "ember_spire": (0.85, 1.55), "tiger_crag": (0.95, 1.55)}      # (seconds: from when, to when)
# what Rex's Masterworks call up (tools/rexfx3d.py, tools/rexmore3d.py): only what would dwindle after the first of these seconds is left whole
REX = {"tide_crest": (1.85, 2.5), "tide_trident": (1.75, 2.42), "ice_prison": (3.12, 3.66), "star_chain": (2.08, 2.56), "star_pillar": (0.95, 1.45), "star_seal": (3.4, 4.1), "judge_hammer": (1.35, 2.15), "judge_quake": (1.05, 1.62), "judge_bolt": (0.34, 0.66),
       "night_gate": (1.85, 2.5), "night_hands": (1.7, 2.4), "levi_jaws": (0.85, 1.42), "drake_skull": (1.55, 2.2), "drake_fall": (1.8, 2.5), "ice_berg": (1.05, 1.85), "ice_bloom": (1.45, 2.2), "star_dipper": (2.15, 2.85), "star_meteor": (0.78, 1.28), "night_claw": (0.98, 1.6),
       "abyss_maw": (2.35, 3.0), "drake_sigil": (1.85, 2.6), "drake_cleft": (1.6, 2.5), "tide_crown": (1.0, 1.85), "levi_crown": (1.0, 1.85)}
REX.update({"black_hole": (2.02, 2.58), "galaxy": (2.7, 3.38), "whale": (1.7, 2.38), "lotus": (1.95, 2.78), "clock": (1.75, 2.58), "jade_spires": (1.3, 1.88), "shell_dome": (4.8, 5.58), "shell_shock": (0.62, 1.38)})      # (the qi swords' own, and the Black Tortoise's)
WHEN.update(REX); WHEN["tiger_art"] = (5.98, 6.74)      # (tools/tigermove.py GONE)
WHEN.update({"basalt_pen": (5.05, 6.1), "red_sun": (2.4, 3.1), "ember_quill": (0.62, 1.2), "tiger_peak": (2.3, 3.2), "dragon_falls": (3.85, 4.7)})      # (tools/gods3d.py)
WHEN.update({"azure_break": (0.55, 1.1), "tiger_rend": (0.55, 1.1), "ember_fan": (0.45, 1.05), "jade_bite": (0.58, 1.1), "black_shatter": (0.42, 1.0)})      # (tools/blow3d.py)
WHEN.update({"great_wave": (2.5, 3.75), "tiger_ridge": (2.1, 3.0), "ember_sun": (1.82, 2.5)})      # (tools/colossus3d.py)
WHEN.update({"tiger_talons": (1.32, 1.9), "tiger_gorge": (1.95, 2.75), "tiger_upheaval": (1.15, 2.05), "ember_wings": (2.5, 3.25), "black_heaven": (1.24, 1.95), "ember_dawn": (2.35, 2.95), "ember_galaxy": (3.7, 5.1)})      # (tools/leap3d.py)
WHEN.update({"azure_sweep": (0.62, 1.2), "azure_sweep_l": (0.62, 1.2), "azure_surge": (1.1, 1.75), "azure_cast": (1.5, 1.7), "azure_thunder": (1.05, 1.7), "azure_upwell": (1.5, 2.6), "ember_brush": (1.62, 1.92), "ember_rebirth": (0.7, 1.7)})      # (tools/anew3d.py)
BIRDS = ("phoenix", "phoenix_chick")
CALLED = BIRDS + ("tide_shark", "ice_lance", "star_sphere", "judge_throw", "night_eye", "night_wraith", "drake_blade", "drake_wings")      # (these go when a script says so: bw:burn)
HOT = ((0.02, (255, 252, 230)), (0.065, (255, 226, 120)), (0.12, (255, 150, 34)), (0.17, (206, 40, 14)), (0.24, (74, 12, 12)))
SPRAY = ((0.03, (255, 255, 255)), (0.08, (222, 243, 253)), (0.13, (150, 206, 242)), (0.18, (60, 140, 226)))      # (the sea's: it goes to foam)
GILT = ((0.02, (255, 255, 255)), (0.06, (255, 240, 190)), (0.10, (240, 186, 80)), (0.15, (150, 158, 184)), (0.2, (34, 38, 58)))      # (the White Tiger's: it goes to gold dust, not fire)

hx = lambda v: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
def edge(*q): return tuple((w, hx(c)) for w, c in zip((0.03, 0.07, 0.12, 0.17, 0.23), q))
OWN = {"tide": edge("fffbee", "f8f4e2", "cdeee6", "6cccdc", "2a9cc8"), "ice": edge("ffffff", "fffdf2", "e2f6fb", "aedcf4", "74b4e6"), "star": edge("fffbea", "fbe8a8", "f0c860", "8262e0", "4a2ca4"), "judge": edge("fffbe8", "ffeca8", "fcd060", "c07a1c", "4a2a10"),
       "night": edge("ffc8b4", "e03a44", "a01c30", "3e2458", "0e0716"), "levi": edge("f8f8dc", "d2ee8c", "8ccc48", "147058", "06201c"), "black": edge("fbfff8", "dcf4e4", "96d8bc", "338a72", "0c241d"), "abyss": edge("f8f8dc", "d2ee8c", "8ccc48", "147058", "06201c"), "drake": edge("fff4d0", "fcc860", "f07848", "a01626", "24040a")}      # (what each goes to: foam, rime, starlight, gold dust, the dark, venom, embers of blood)
OWN.update({"black_hole": edge("ffffff", "d8c4ff", "9a6cf0", "4a24a0", "12062c"), "galaxy": OWN["star"], "whale": SPRAY, "lotus": OWN["ice"], "clock": OWN["judge"], "jade": OWN["black"], "shell": OWN["black"]})
def expr(name): return "variable.burn = query.property('bw:burn');" if name in CALLED else "variable.burn = math.clamp((query.life_time - %.2f) / %.2f, 0, 1);" % (WHEN[name][0], WHEN[name][1] - WHEN[name][0])

OWN.update({"black_heaven": edge("f6f0fd", "d2b2ec", "9a68cc", "522684", "120c20"), "azure": SPRAY, "dragon": SPRAY, "basalt": OWN["black"]})      # (whatever is of water goes as spray)
def order(name, V):
    """What burns first (0) and last (1), by where it stands."""
    lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2
    if name.split("_")[0] in ("ice", "star", "judge") and name not in WHEN: d = -np.linalg.norm(V - mid, axis=1)
    elif name in ("tide_shark", "night_wraith"): d = -V[:, 2]
    elif name in BIRDS: c = np.array([mid[0], lo[1] + (hi[1] - lo[1]) * 0.5, mid[2]]); d = -np.linalg.norm((V - c) * [1, 0.8, 0.8], axis=1)
    elif name == "ember_galaxy": d = np.linalg.norm(V - np.median(V, 0), axis=1)      # (from the heart outward)
    elif name == "ember_seal": d = -np.hypot(V[:, 0], V[:, 2])
    else: d = -V[:, 1] - 0.35 * np.hypot(V[:, 0], V[:, 2])
    r = np.argsort(np.argsort(d)); return r / max(1, len(d) - 1)

def stages(name, tex, V, UV, Q):
    """The six pictures. V, UV, Q: every face of the model as it stands (spectacle3d.posed), its texture coordinates in dots."""
    T = np.asarray(tex.convert("RGBA")); H, W = T.shape[:2]; k = 2 if W > 512 or H > 512 else 1; Q = np.asarray(Q); U = UV[Q]; mid = V[Q].mean(1); o = order(name, mid); g = np.random.default_rng(len(Q)); thr = np.ones((H, W)); a = np.floor(U.min(1) + 0.02).astype(int); b = np.ceil(U.max(1) - 0.02).astype(int); own = g.random(len(Q))
    for (x0, y0), (x1, y1), oo, w in zip(a, b, o, own): thr[y0:y1, x0:x1] = 0.72 * oo + 0.10 * w                    # (each face its turn)
    n = np.kron(g.random((H // 2 + 1, W // 2 + 1)), np.ones((2, 2)))[:H, :W]; thr = thr + (0.05 if name in BIRDS + ("ember_wings",) else 0.18) * n; out = []                                                                     # (and ragged within it)
    for s in range(1, STAGES + 1):
        p = s / (STAGES + 0.35) * 1.04; d = thr - p; im = T.copy(); on = im[..., 3] > 0; was = 9
        for lim, col in reversed(OWN[name] if name in OWN else OWN[name.split("_")[0]] if name.split("_")[0] in OWN else GILT if name.startswith("tiger") else SPRAY if name.startswith(("sea", "great")) else HOT): im[(d < lim) & on, :3] = col
        im[d < 0, 3] = 0
        if k == 2:                                                   # (half as fine: it is seen for a tenth of a second)
            h = im[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2, 4).transpose(0, 2, 1, 3, 4).reshape(H // 2, W // 2, 4, 4); pick = h[..., 3].argmax(2); im = np.take_along_axis(h, pick[..., None, None], 2)[:, :, 0]
        out.append(Image.fromarray(im, "RGBA"))
    return out

def controller():
    names = ["Texture.default"] + [f"Texture.b{i}" for i in range(1, STAGES + 1)]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.burning": {"arrays": {"textures": {"Array.burn": names}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.burn[math.clamp(math.floor(variable.burn * {STAGES + 0.99}), 0, {STAGES})]"], "ignore_lighting": True}}}
