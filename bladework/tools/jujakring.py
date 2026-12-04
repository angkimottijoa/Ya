"""The Vermilion Bird's ring of fire (bw:jujak_ring) - a 3D model - and its burst, at the end of the art.

When the afterimages close on the foe a band of fire is called up round it: it whips round three times, fast and unevenly
(surging, dragging, twice tipping onto a slant), then winds itself into a ball - the orbit shrinks, the turns quicken and
its plane rolls over and over so the band lays itself over a lumpy sphere like yarn on a ball, a white-hot heart swelling
inside - holds a breath, then starts to come loose again, spinning faster and burning white, and bursts: the band flung
apart, a fireball, a shock of fire racing over the ground, a column of flame, embers raining down.

The model is one band of N links (each a flat strip standing across the orbit), every link placed by Molang from
query.life_time alone (no script per frame): link i sits `lag_i` turns behind the head on an orbit whose radius, slant
and roll are functions of where on it the link is and of the time. The same expressions are evaluated here in Python
for the preview, so what is judged is what the game draws.

    python3 tools/jujakring.py previews/jujak_ring.png [previews/jujak_ring.gif]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

N = 56                                         # links in the band
TAIL = 0.72                                    # turns the tail lags the head (spinning)
R0, R_BALL = 1.7, 0.85                         # blocks
TS, TW, TH, TU, TE = 0.90, 0.24, 0.14, 0.22, 0.10   # s: three turns; winding up; holding; coming loose; flung apart
TX = TS + TW + TH + TU                         # the burst
LINK_W = 8                                     # texture px per link (along the band)
BAND_H = 32                                    # texture px across the band

# ---- the expressions (Molang; T is query.life_time; trig in degrees) ------------------------------------------------
E = dict(
    u=f"math.clamp(T / {TS}, 0, 1)",
    w=f"math.clamp((T - {TS}) / {TW}, 0, 1)",
    h=f"math.clamp((T - {TS + TW}) / {TH}, 0, 1)",
    x=f"math.clamp((T - {TS + TW + TH}) / {TU}, 0, 1)",
    e=f"math.clamp((T - {TX}) / {TE}, 0, 1)",
    fs=f"(1 - math.clamp((T - {TS - 0.04}) / 0.08, 0, 1))",
    sq=f"math.exp(-((T - {TX - 0.04}) / 0.03) * ((T - {TX - 0.04}) / 0.03))",                 # the squash just before it bursts
    sh=f"math.clamp((T - {TX - 0.1}) / 0.1, 0, 1)",                                              # drawn in, the last two frames
    pu=f"math.exp(-((T - {TS + TW + TH - 0.05}) / 0.03) * ((T - {TS + TW + TH - 0.05}) / 0.03))",   # a beat at the end of the hold
)
# head turns: three uneven turns; winding (2.2 more, quickening); a slow breath; coming loose (faster again)
HEAD = ("(3 * {u} + {fs} * (0.075 * math.sin(1080 * {u} + 23) + 0.024 * math.sin(2520 * {u} + 115))"
        " + 2.2 * math.pow({w}, 0.8) + 0.5 * {h} + 1.6 * math.pow({x}, 1.4) + 0.6 * {e})")
BALL = "({w} * (1 - 0.08 * {x}))"                                       # how wound up it is (coming loose: partly undone)


def sub(s):
    for _ in range(3):
        s = s.format(**{k: f"({v})" for k, v in E.items()}, head=HEAD, ball=BALL)
    return s


# two bands: the great one, and a thinner one a third of a turn ahead of it on its own slant (a cage of fire round the foe)
BANDS = [dict(n=N, tail=TAIL, off=0.0, wk=1.0, rk=1.0, base=(0, 0), ph=40, bumps=True),
         dict(n=34, tail=0.46, off=0.36, wk=0.62, rk=1.14, base=(24, -16), ph=200, bumps=False)]


def link_exprs(i, bd=0):
    """Molang for link i of band bd (0 the tail): its turns th, radius r, slant (tx, tz), width wid, length scale len, roll."""
    B = BANDS[bd]; n = B["n"]; q = i / (n - 1)
    lag = f"({B['tail'] * (1 - q):.4f} * (1 + 1.3 * {{w}}))"              # (wound: the band wraps further round the ball)
    th = f"({{head}} + {B['off']} - {lag})"
    b = "{ball}"
    r_spin = f"({R0 * B['rk']} * (1 + 0.1 * math.sin(600 * {th} + {B['ph']}) + 0.05 * math.sin(1560 * {th} + {B['ph']})))"
    r_ball = f"({R_BALL} * (1 + 0.12 * math.sin(470 * {th} + {B['ph']}) + 0.06 * math.sin(830 * {th} + 20)))"   # (lumpy, but smooth along the band)
    r = f"(math.lerp({r_spin}, {r_ball}, {b}) * (1 + 0.15 * {{x}}) * (1 + 0.15 * {{pu}}) * (1 - 0.2 * {{sh}}) * (1 - 0.2 * {{sq}}) * (1 + 2.5 * math.pow({{e}}, 0.6)))"
    d0, d1, d2 = f"(({th} - 0.42) / 0.2)", f"(({th} - 1.11) / 0.27)", f"(({th} - 2.34) / 0.21)"
    t0 = f"(-26 * math.exp(-{d0} * {d0}))"                                # (and once the other way, early)
    t1 = f"(38 * math.exp(-{d1} * {d1}))"                                 # twice onto a slant while spinning
    t2 = f"(28 * math.exp(-{d2} * {d2}))"
    tx_s, tz_s = f"({t1} * 0.454 - {t2} * 0.857 + {t0} * 0.2)", f"({t1} * 0.891 + {t2} * 0.515 + {t0} * 0.98)"
    if not B["bumps"]:                                                    # (the thin band: its own steady slant, wavering)
        tx_s, tz_s = f"({B['base'][0]} + 8 * math.sin(300 * {th}))", f"({B['base'][1]} + 8 * math.cos(260 * {th}))"
    tx_b = f"(74 * math.sin(250 * {th} + {30 + 90 * bd}))"                           # wound: the plane rolling over as it goes round,
    tz_b = f"(66 * math.cos(170 * {th} + {50 + 70 * bd}))"                           # so turn after turn lies over the ball askew
    tx, tz = f"math.lerp({tx_s}, {tx_b}, {b})", f"math.lerp({tz_s}, {tz_b}, {b})"
    qr = min(max(q, 7 / (n - 1)), (n - 11) / (n - 1))                                        # (over the last links the twist stops: no fanned deck)
    th_r = f"({{head}} + {B['off']} - ({B['tail'] * (1 - qr):.4f} * (1 + 1.3 * {{w}})))"
    roll = f"((55 * {th_r} + 35) * (1 - {b}))"
    if qr != q: tx, tz = tx.replace(th, th_r), tz.replace(th, th_r)       # (and its slant: the tip runs on as one straight blade)     # (wound: lying flat on the ball)            # (the band twists about its length as it runs)
    tip = min(1.0, 0.25 + 0.75 * (n - 1 - i) / 7)                       # (the head narrows to a point, not a fanned deck)
    wid = (f"({B['wk'] * tip:.4f} * math.pow({max(q, 0.001):.4f}, 0.7 * (1 - {b})) * math.pow(math.clamp({r} / {R0}, 0.25, 1), 0.45)"
           f" * (1 - 0.45 * {b}) * (1 - 0.35 * {{x}}) * math.pow(1 - {{e}}, 3))")                     # (coming loose: gaps open between the turns)
    ln = f"({r} * (1 + 1.3 * {{w}}) * 1.4 * {B['tail'] / TAIL * (N - 1) / (n - 1):.4f} * (1 - 0.8 * {{e}}))"
    return {k: sub(v) for k, v in dict(th=th, r=r, tx=tx, tz=tz, wid=wid, len=ln, roll=roll).items()}


CORE = {k: sub(v) for k, v in dict(
    s=f"(0.8 * math.clamp((T - {TS + 0.5 * TW}) / {0.5 * TW}, 0, 1) * (1 + 0.35 * {{x}}) * (1 + 0.15 * {{pu}}) * (1 - 0.15 * {{sh}}) * (1 + 0.08 * math.sin(T * 3300)) * (1 + 0.14 * {{x}} * math.sin(T * 2100)) * (1 - {{e}}))",
    sx="(1 + 0.3 * {sq})", sy="(1 - 0.4 * {sq})",
    rx="(T * 410)", ry="(T * 630)", rz="(T * 290)").items()}


# ---- Python evaluation of the same expressions -----------------------------------------------------------------------
class _M:
    sin = staticmethod(lambda a: math.sin(math.radians(a)))
    cos = staticmethod(lambda a: math.cos(math.radians(a)))
    clamp = staticmethod(lambda v, a, b: min(max(v, a), b))
    pow = staticmethod(lambda b, e: math.pow(b, e) if b > 0 else (0.0 if b == 0 else (math.pow(b, e) if float(e).is_integer() else float("nan"))))
    lerp = staticmethod(lambda a, b, t: a + (b - a) * t)
    exp = staticmethod(math.exp)
    abs = staticmethod(abs)


_CODE = {}


def ev(expr, T):
    c = _CODE.get(expr)
    if c is None: c = _CODE[expr] = compile(expr, "<m>", "eval")
    return eval(c, {"math": _M, "T": T})


def molang(expr):
    return expr.replace("T", "query.life_time").replace("query.life_time", "query.life_time")


LINKS = [(bd, i, round(i * (N - 1) / (B["n"] - 1)), link_exprs(i, bd)) for bd, B in enumerate(BANDS) for i in range(B["n"])]


def rot(axis, deg):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def links_at(T):
    """Each link's world frame at time T (relative to the ring's centre): (centre, along, across, half length, half width)."""
    out = []
    for bd, i, col, L in LINKS:
        th, r, tx, tz, wid, ln, rl = (ev(L[k], T) for k in ("th", "r", "tx", "tz", "wid", "len", "roll"))
        M = rot((0, 0, 1), tz) @ rot((1, 0, 0), tx) @ rot((0, 1, 0), -360 * th)      # (Bedrock: z, then x... as bones nest)
        Q = M @ rot((0, 0, 1), rl)                                                       # (the link rolled about its length)
        c = M @ np.array([r, 0, 0]); along = Q @ np.array([0, 0, 1.0]); across = Q @ np.array([0, 1.0, 0])
        out.append((c, along, across, 2 * math.pi * TAIL / (N - 1) * ln / 2, wid / 2, col))
    return out


# ---- the band's painting -------------------------------------------------------------------------------------------
EMBER = [(0.00, (255, 250, 222)), (0.14, (255, 214, 92)), (0.34, (255, 132, 30)), (0.60, (240, 62, 12)), (0.85, (180, 26, 4)), (1.0, (120, 14, 2))]
HOT = [(0.00, (255, 255, 245)), (0.30, (255, 240, 170)), (0.55, (255, 186, 70)), (0.80, (255, 110, 24)), (1.0, (210, 44, 8))]


def ramp(stops, u):
    u = np.clip(u, 0, 1); out = np.zeros(u.shape + (3,))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        m = (u >= a) & (u <= b); f = ((u - a) / (b - a))[m][:, None]
        out[m] = np.array(ca) * (1 - f) + np.array(cb) * f
    return out


def vnoise(x, y, seed):
    rng = np.random.default_rng(seed); g = rng.random((64, 64))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[yi % 64, xi % 64]; b = g[yi % 64, (xi + 1) % 64]; c = g[(yi + 1) % 64, xi % 64]; d = g[(yi + 1) % 64, (xi + 1) % 64]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def band_texture(frame, hot=False):
    """One frame of the band (RGBA): N*LINK_W along (tail at left, head at right) by BAND_H across; the outer face on top,
    its back below, and the heart's patch after them."""
    W = N * LINK_W
    yy, xx = np.mgrid[0:BAND_H, 0:W].astype(float)
    q = xx / (W - 1); v = (yy + 0.5) / BAND_H * 2 - 1                         # (0 tail .. 1 head; -1 .. 1 across)
    # tongues of flame off both edges, leaning back towards the tail, licking (each frame the noise runs on)
    n1 = vnoise(xx * 0.11 + frame * 1.7, (yy > BAND_H / 2) * 9 + frame * 0.3, 5)
    n2 = vnoise(xx * 0.33 + frame * 2.9, (yy > BAND_H / 2) * 5 + 3, 9)
    reach = 0.52 + 0.4 * (n1 ** 1.6) + 0.12 * n2                               # (how far across the flame reaches here)
    reach *= 0.75 + 0.25 * q
    d = np.abs(v) / reach                                                       # (0 the middle, 1 the edge of the flame)
    alpha = d < 1
    alpha &= ~((q < 0.25) & (vnoise(xx * 0.5, yy * 0.5 + frame * 3, 13) > q / 0.25 * 0.9 + 0.1))   # (the tail breaking up)
    heat = np.clip(d * 0.95 + (1 - q) * 0.35 - 0.12 * n2, 0, 1)
    heat -= 0.1 * np.sin(2 * np.pi * (xx - frame * 8) / 32)                     # (a shimmer running along it, a texel a tick)
    core = (q > 0.1) & (np.abs(v) < 0.07 + 0.06 * q)                            # the white-hot spine, 2-3 px, the length of it
    heat[core] = 0.02 * (1 - q[core]); heat = np.clip(heat, 0, 1)
    stops = EMBER                                                                # (hot: only the heart burns whiter)
    rgb = ramp(stops, heat)
    edge = alpha & ~(np.roll(alpha, 1, 0) & np.roll(alpha, -1, 0))
    rgb[edge] = rgb[edge] * 0.75 + np.array(stops[-1][1]) * 0.25
    front = np.dstack([rgb, alpha * 255.0])
    back = front.copy(); back[..., :3] = ramp(stops, np.clip(heat * 0.6 + 0.4, 0, 1)) * 0.85           # (its back: deeper red)
    back[..., :3][core] = ramp(stops, np.zeros(core.sum()) + 0.08)                  # (but the spine shows from either side)
    heart = np.zeros((BAND_H, BAND_H, 4))
    hy, hx = np.mgrid[0:BAND_H, 0:BAND_H].astype(float)
    hn = vnoise(hx * 0.3 + frame * 2, hy * 0.3, 21)
    heart[..., :3] = ramp(HOT if hot else EMBER, np.clip(hn * (0.5 if hot else 0.75) + (0.0 if hot else 0.15), 0, 1)); heart[..., 3] = 255
    out = np.zeros((BAND_H * 2 + BAND_H, W, 4)); out[:BAND_H] = front; out[BAND_H:2 * BAND_H] = back; out[2 * BAND_H:, :BAND_H] = heart
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


TEX_W, TEX_H = N * LINK_W, BAND_H * 3
FRAMES = 4

# ---- the model -----------------------------------------------------------------------------------------------------
LINK_LEN = 2 * math.pi * TAIL / (N - 1) * 16      # px along a link at radius 1


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for bd, i, col, _ in LINKS:
        u0 = col * LINK_W; nm = f"{bd}_{i}"
        bones.append({"name": f"t{nm}", "parent": "root", "pivot": [0, 0, 0]})
        bones.append({"name": f"s{nm}", "parent": f"t{nm}", "pivot": [0, 0, 0]})
        bones.append({"name": f"q{nm}", "parent": f"s{nm}", "pivot": [0, 0, 0], "cubes": [{
            "origin": [-0.05, -8, -LINK_LEN / 2], "size": [0.1, 16, LINK_LEN],
            "uv": {"east": {"uv": [u0, 0], "uv_size": [LINK_W, BAND_H]}, "west": {"uv": [u0, BAND_H], "uv_size": [LINK_W, BAND_H]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.jujak_ring", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 24, "visible_bounds_height": 24, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}


def animation():
    bones = {}
    for bd, i, col, L in LINKS:
        nm = f"{bd}_{i}"
        bones[f"t{nm}"] = {"rotation": [molang(L["tx"]), 0, molang(L["tz"])]}
        bones[f"s{nm}"] = {"rotation": [0, molang(f"(-360 * {L['th']})"), 0]}
        bones[f"q{nm}"] = {"position": [molang(f"({L['r']} * 16)"), 0, 0], "rotation": [0, 0, molang(L["roll"])],
                          "scale": [1, molang(L["wid"]), molang(L["len"])]}
    return {"format_version": "1.8.0", "animations": {"animation.bw.jujak_ring.burn": {"loop": True, "bones": bones}}}


def write(rp, bp):
    tx = os.path.join(rp, "textures", "entity")
    for k in range(FRAMES):
        band_texture(k).save(os.path.join(tx, f"bw_jujak_ring_{k}.png"))
        band_texture(k, hot=True).save(os.path.join(tx, f"bw_jujak_ring_h{k}.png"))
    json.dump(geometry(), open(os.path.join(rp, "models", "entity", "bw_jujak_ring.geo.json"), "w"))
    json.dump(animation(), open(os.path.join(rp, "animations", "bw_jujak_ring.animation.json"), "w"))
    texs = {f"f{k}": f"textures/entity/bw_jujak_ring_{k}" for k in range(FRAMES)}
    texs.update({f"f{FRAMES + k}": f"textures/entity/bw_jujak_ring_h{k}" for k in range(FRAMES)})
    json.dump({"format_version": "1.8.0", "render_controllers": {"controller.render.bw.jujak_ring": {
        "arrays": {"textures": {"Array.frames": [f"Texture.f{k}" for k in range(2 * FRAMES)]}},
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": [f"Array.frames[math.mod(math.floor(query.life_time * 20), {FRAMES}) + (query.life_time > {TS + TW + TH} ? {FRAMES} : 0)]"],
        "ignore_lighting": True}}}, open(os.path.join(rp, "render_controllers", "bw_jujak_ring.render_controllers.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:jujak_ring", "materials": {"default": "entity_alphatest"}, "textures": texs,
        "geometry": {"default": "geometry.bw.jujak_ring"},
        "animations": {"burn": "animation.bw.jujak_ring.burn"}, "scripts": {"animate": ["burn"]},
        "render_controllers": ["controller.render.bw.jujak_ring"]}}}, open(os.path.join(rp, "entity", "bw_jujak_ring.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:jujak_ring", "is_spawnable": False, "is_summonable": True, "is_experimental": False},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": 3.0, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "jujak_ring.json"), "w"), indent=1)
    particles(rp)
    script_data(bp)


def script_data(bp):
    """BP/scripts/jujak_ring_data.js: the choreography as data, for jujak.js ring() to play tick by tick."""
    rows = []
    for t, kind, at, v in choreography():
        m = {}
        for k, x in v.items():
            if isinstance(x, (list, tuple)):
                for ax, c in zip("xyz", x): m[f"{k}{ax}"] = round(float(c), 4)
            else: m[k] = round(float(x), 4)
        if kind in ("jj_flame", "jj_flake"):
            for k in ("d0", "da", "db", "ax", "ay", "az", "bx", "by", "bz", "vx", "vy", "vz", "j", "rise"): m.setdefault(k, 0)
            m.setdefault("n", 1)
        if kind in ("jjr_ball", "jjr_blast", "jjr_puff"): m.setdefault("hold", 0)
        rows.append([t, "bw:" + kind, [round(float(c), 4) for c in at], m])
    with open(os.path.join(bp, "scripts", "jujak_ring_data.js"), "w") as f:
        f.write("// generated by tools/jujakring.py - the Vermilion ring's choreography (tick, particle, at from the foe's feet, variables)\n")
        f.write(f"export const RING_Y = {RING_Y}, X_TICK = {X_TICK}, GONE = {X_TICK + round(TE / TICK) + 1};\n")
        f.write("export const EVENTS = " + json.dumps(rows, separators=(",", ":")) + ";\n")


# ---- the burst's particles (written to the pack; the preview draws the very same motion) ---------------------------
def _paint_puff(frame, S=32):
    """Grey-brown smoke, puffy (a few round lobes), lit warm from below; eaten away frame by frame."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    f = np.full_like(xx, 9.0); X, Y = (xx - c) / (S / 2), (yy - c) / (S / 2)
    LOBES = [(0, 0.12, 0.5), (-0.42, -0.05, 0.4), (0.4, -0.02, 0.42), (-0.15, -0.42, 0.4), (0.22, -0.4, 0.36), (0.05, 0.5, 0.34), (-0.5, 0.35, 0.3)]
    sh = np.full_like(xx, 9.0)
    for lx, ly, lr in LOBES:
        d = np.hypot(X - lx, Y - ly) / lr; f = np.minimum(f, d)
        sh = np.minimum(sh, np.hypot(X - lx + 0.16 * lr, Y - ly + 0.16 * lr) / lr)   # (each lobe lit from the top-left)
    holes = vnoise(xx * 0.16, yy * 0.16, 30 + frame)                              # (eaten in round clusters, not pixels)
    a = (f < 1) & (holes > -1.0 + 0.42 * frame + 0.3 * f * frame / 3)
    tone = np.where(sh < 0.55, 2, np.where(sh < 0.9, 1, 0))                       # highlight, mid, shadow
    PAL = np.array([[50, 46, 45], [86, 80, 76], [122, 114, 108]], float)
    rgb = PAL[tone]
    edge = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    rgb[edge & (X + Y > 0)] = (52, 48, 47)                                          # (a rim, darker on the shaded side)
    return np.dstack([rgb, a * 255.0])


def _paint_shock(frame, S=128):
    """A thin ring (~0.07 of its radius): a white-gold leading edge, dark crimson trailing inside; eaten away, frame by frame."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    r = np.hypot(xx - c, yy - c) / (S / 2); ang = np.arctan2(yy - c, xx - c)
    th = 0.075 * (1 - 0.18 * frame) * (0.7 + 0.6 * vnoise(ang * 7 + 30, np.zeros_like(xx), 41))
    u = (0.97 - r) / th                                                          # 0 at the leading (outer) edge, 1 at the trailing
    n = vnoise(ang * 22 + 5, r * 20, 60 + frame)
    a = (u >= 0) & (u <= 1) & (n > -0.15 + 0.22 * frame + 0.25 * u)            # (eroding from the trailing edge first)
    rgb = ramp(EMBER, np.clip(u * 0.95 + 0.12 * frame, 0, 1))
    return np.dstack([rgb, a * 255.0])


FIRE = [(0.0, (255, 250, 226)), (0.16, (255, 226, 120)), (0.36, (255, 160, 46)), (0.58, (226, 84, 24)),
        (0.78, (138, 36, 18)), (1.0, (74, 44, 38))]                              # white-yellow, gold, orange, crimson, char, smoke


def _paint_fireball(frame, variant, S=32):
    """A puffy, rounded blob of fire (no outline), its value by age and by depth into it; eaten away as it burns out."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    rg = np.random.default_rng(100 + variant)
    lobes = [(0, 0, 0.62)] + [(math.cos(a) * d, math.sin(a) * d, rr) for a, d, rr in
                              zip(rg.uniform(0, 2 * math.pi, 4), rg.uniform(0.28, 0.42, 4), rg.uniform(0.3, 0.42, 4))]
    grow = 1 + 0.06 * frame
    f = np.full_like(xx, 9.0)                                                    # distance (in lobe radii) to the nearest lobe's edge
    for lx, ly, lr in lobes:
        f = np.minimum(f, np.hypot((xx - c) / (S / 2) - lx, (yy - c) / (S / 2) - ly) / (lr * grow))
    n = vnoise(xx * 0.3, yy * 0.3, 7 + variant * 13 + frame * 3)
    a = (f < 1) & (n > -1.2 + 0.34 * frame + 0.45 * f * frame / 5)             # (holes open from the rim inward)
    heat = np.clip(0.38 * f ** 1.8 + (frame / 5) ** 1.3 * 0.85 + 0.08 * n, 0, 1)
    rgb = ramp(FIRE, heat)
    return np.dstack([rgb, a * 255.0])


def _paint_heart(S=32):
    """The heart: a lumpy blob of white-yellow fire, gold at its rim (two of them, crossed and spinning)."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    f = np.full_like(xx, 9.0)
    for lx, ly, lr in [(0, 0, 0.66), (-0.36, -0.22, 0.42), (0.34, -0.3, 0.4), (0.3, 0.32, 0.42), (-0.3, 0.36, 0.38)]:
        f = np.minimum(f, np.hypot((xx - c) / (S / 2) - lx, (yy - c) / (S / 2) - ly) / lr)
    n = vnoise(xx * 0.3, yy * 0.3, 77)
    heat = np.clip(0.42 * f ** 2 + 0.07 * n, 0, 1)
    return np.dstack([ramp(FIRE, heat), (f < 1) * 255.0])


def _paint_halo(S=32):
    """A soft warm glow round the heart (blended)."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    r = np.hypot(xx - c, yy - c) / (S / 2)
    a = np.clip(1 - r, 0, 1) ** 1.8
    rgb = np.zeros((S, S, 3)) + np.array([255, 196, 96])
    return np.dstack([rgb, a * 255.0])


def _paint_lick(frame, W=16, H=24):
    """A small flame on the ground: a bold wavy body, a main tip pushed off to one side and a shorter fork beside it with
    a clear notch between; three hard steps of colour (white-yellow, orange, crimson) and a dark crimson pixel at the
    tip. Four frames flickering about 20% in height."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    hgt = [1.0, 0.8, 0.95, 0.82][frame]; lean = [1.6, 2.4, 1.2, 2.0][frame]
    u = (H - 1 - yy) / (H - 1) / hgt                                              # 0 the root, 1 the main tip
    cx = W / 2 - 0.5 + lean * u ** 1.5 + 0.7 * np.sin(u * 6 + frame * 2.1)
    body = (W / 2 - 1.5) * np.clip(1 - u, 0, 1) ** 0.5 * np.clip(u * 6 + 0.5, 0, 1)
    a = (np.abs(xx - cx) < body) & (u <= 1)
    fu = u / 0.62                                                                 # the fork: shorter, off the other side
    fx = W / 2 - 0.5 - 3.6 * np.clip(fu - 0.35, 0, 1) - 0.4 * frame % 2
    fork = (np.abs(xx - fx) < 2.4 * np.clip(1 - fu, 0, 1) ** 0.6) & (fu > 0.35) & (fu <= 1)
    notch = (u > 0.42) & (u < 0.75) & (np.abs(xx - (cx + fx) / 2) < 0.9)         # (the gap between them)
    a = (a | fork) & ~notch
    rgb = np.zeros((H, W, 3))
    band = np.where(u < 0.28, 0, np.where(u < 0.62, 1, 2))
    rgb[:] = np.array([[255, 236, 150], [255, 146, 36], [206, 56, 20]], float)[band]
    rgb[a & (np.abs(xx - cx) > body * 0.7) & (band == 0)] = (255, 190, 70)       # (its sides a step cooler)
    tipy = int(round((H - 1) - (H - 1) * hgt * 0.97)); tipx = int(np.clip(round(W / 2 - 0.5 + lean * 0.95), 0, W - 1))
    if 0 <= tipy < H: a[tipy, tipx] = True; rgb[tipy, tipx] = (120, 24, 14)
    return np.dstack([rgb, a * 255.0])


def _paint_scorch(frame, S=64):
    """The ground scorched: darkest at its heart, brown and broken at the rim with streaks flung outward; cracks of
    ember branching out from the middle (orange, yellow along their spine), cooling crack by crack from the rim in."""
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    r = np.hypot(xx - c, yy - c) / (S / 2); ang = np.arctan2(yy - c, xx - c)
    spokes = 0.12 * np.clip(np.sin(ang * 11 + 2 * vnoise(ang * 3, np.zeros_like(xx), 4)), 0, 1) ** 3
    edge = 0.74 + 0.12 * vnoise(ang * 5 + 3, np.zeros_like(xx), 11) + spokes
    rr = r / edge
    holes = vnoise(xx * 0.14, yy * 0.14, 90 + frame)
    a = (rr < 1) & (holes > -1.0 + 0.45 * frame + 0.8 * rr ** 2 * (0.25 + frame / 4))
    a &= ~((rr > 0.66) & (np.random.default_rng(13 + frame).random((S, S)) < (rr - 0.66) * (2.2 + 0.8 * frame)))   # (a dithered scatter at the rim, thinning from the edge in)
    rgb = ramp([(0, (26, 20, 18)), (0.55, (44, 33, 27)), (0.85, (70, 52, 38)), (1, (88, 66, 46))], rr)
    # cracks: branching walks out from the middle
    g = np.random.default_rng(21); heatmap = np.full((S, S), -1.0)
    def walk(x, y, a0, ln, depth):
        for k in range(ln):
            out = math.atan2(y - c, x - c) if (x, y) != (c, c) else a0
            a0 = 0.6 * a0 + 0.4 * out + g.normal(0, 0.5)                        # (wandering, but outward)
            q8 = round(a0 / (math.pi / 4)) * (math.pi / 4)                       # (eight ways)
            x += math.cos(q8); y += math.sin(q8)
            ix, iy = int(round(x)), int(round(y))
            if not (0 <= ix < S - 1 and 0 <= iy < S - 1): return
            d = math.hypot(x - c, y - c) / (S / 2)
            if d < 0.45 and depth == 0:
                for ox, oy in ((1, 0), (0, 1)): heatmap[iy + oy, ix + ox] = max(heatmap[iy + oy, ix + ox], d)
            heatmap[iy, ix] = max(heatmap[iy, ix], d + 10)                          # (the spine: 1 px further out)
            if depth < 1 and g.random() < 0.07: walk(x, y, a0 + g.choice([-0.9, 0.9]), ln // 2, depth + 1)
    for k in range(7): walk(c + g.normal(0, 1.5), c + g.normal(0, 1.5), 2 * math.pi * k / 7 + g.normal(0, 0.25), int(S * 0.36), 0)
    crack = heatmap >= 0; spine = heatmap >= 10; dist = np.where(spine, heatmap - 10, heatmap)
    hot = crack & a & (dist < 1.0 - 0.33 * frame)                                  # (cooling from the rim in)
    cold = crack & a & ~hot
    rgb[cold] = (60, 28, 20)
    glow = ramp([(0, (255, 214, 100)), (0.3, (255, 140, 40)), (0.65, (214, 70, 24)), (1, (150, 36, 16))], np.clip(dist + 0.25 * frame, 0, 1))
    rgb[hot] = glow[hot] * (1 - 0.18 * frame)
    return np.dstack([rgb, a * 255.0])


def _paint_core(S=32):
    yy, xx = np.mgrid[0:S, 0:S].astype(float); c = (S - 1) / 2
    r = np.hypot(xx - c, yy - c) / (S / 2); ang = np.arctan2(yy - c, xx - c)
    edge = 0.7 + 0.3 * vnoise(ang * 4 + 20, np.zeros_like(xx), 51)
    a = r < edge
    rgb = ramp(HOT, np.clip(r / edge, 0, 1) ** 1.5)
    return np.dstack([rgb, a * 255.0])


def _paint_suck(W=8, H=32):
    """A streak drawn inward: its head (the top, the way it goes) bright and thick, its tail dim and thin."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u = yy / (H - 1)                                                              # 0 the head, 1 the tail
    half = (W / 2) * (1 - 0.8 * u)
    a = np.abs(xx + 0.5 - W / 2) < half
    return np.dstack([ramp(EMBER, np.clip(u * 0.95, 0, 1)), a * 255.0])


def _paint_streak(W=8, H=32):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u = yy / (H - 1); half = (W / 2) * (0.25 + 0.75 * (1 - u)) * np.sin(np.pi * np.clip(u * 1.1, 0, 1)) ** 0.3
    a = np.abs(xx + 0.5 - W / 2) < half
    rgb = ramp(EMBER, np.clip(u * 0.9 + np.abs(xx + 0.5 - W / 2) / W, 0, 1))
    return np.dstack([rgb, a * 255.0])


def _save(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(path)


# the burst's flames: thrown out from a ball of radius r0 every way (flattened by ys, lifted by yb), slowed hard (k),
# then rising (rise) as they burn out; each held till d0 + dd*r4. Its colour goes white-gold, flame, crimson, char.
P = dict(phi="(variable.particle_random_1 * 360)", cz="(variable.particle_random_2 * 2 - 1)")
P["sz"] = f"math.sqrt(1 - {P['cz']} * {P['cz']})"
P["D"] = "(variable.d0 + variable.dd * variable.particle_random_4)"
P["T"] = f"math.max(0, variable.particle_age - {P['D']})"
P["C"] = f"math.clamp({P['T']} / variable.life, 0, 1)"
P["S"] = f"((1 - math.exp(-variable.k * {P['T']})) / variable.k * variable.speed * (0.65 + 0.55 * variable.particle_random_3) + variable.r0)"
BLAST_POS = [f"{P['sz']} * math.cos({P['phi']}) * {P['S']}",
             f"({P['cz']} * variable.ys + variable.yb) * {P['S']} + 0.5 * variable.rise * {P['T']} * {P['T']}",
             f"{P['sz']} * math.sin({P['phi']}) * {P['S']}"]


def particles(rp):
    tx = os.path.join(rp, "textures", "particle"); pd = os.path.join(rp, "particles")
    _save(np.concatenate([_paint_puff(k) for k in range(4)], 1), os.path.join(tx, "bw_jj_puff.png"))
    _save(np.concatenate([_paint_shock(k) for k in range(4)], 1), os.path.join(tx, "bw_jj_shock.png"))
    _save(np.concatenate([np.concatenate([_paint_fireball(f, v) for f in range(6)], 1) for v in range(4)], 0), os.path.join(tx, "bw_jj_fireball.png"))
    _save(_paint_core(), os.path.join(tx, "bw_jj_core.png"))
    _save(np.concatenate([_paint_heart(), _paint_halo()], 1), os.path.join(tx, "bw_jj_heart.png"))
    _save(np.concatenate([_paint_scorch(k) for k in range(4)], 1), os.path.join(tx, "bw_jj_scorch.png")); _save(np.concatenate([_paint_lick(k) for k in range(4)], 1), os.path.join(tx, "bw_jj_lick.png"))
    _save(_paint_streak(), os.path.join(tx, "bw_jj_streak.png")); _save(_paint_suck(), os.path.join(tx, "bw_jj_suck.png"))

    def put(pid, comps, tex, material="particles_blend"):
        json.dump({"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": pid, "basic_render_parameters": {"material": material, "texture": "textures/particle/" + tex}},
            "components": comps}}, open(os.path.join(pd, pid.split(":")[1] + ".particle.json"), "w"), indent=1)
    once = {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {}}
    life = {"minecraft:particle_lifetime_expression": {"max_lifetime": f"{P['D']} + variable.life * (0.8 + 0.4 * variable.particle_random_3)"}}
    C = P["C"]
    FRAME = f"math.floor(math.clamp(({P['T']} - variable.hold) / (variable.life - variable.hold) * (0.7 + 0.6 * variable.particle_random_3), 0, 0.999) * 6) * 32"
    put("bw:jjr_blast", dict(once, **life, **{
        "minecraft:particle_motion_parametric": {"relative_position": BLAST_POS},
        "minecraft:particle_appearance_billboard": {
            "size": [f"variable.size * 1.2 * math.min(1, 0.4 + {P['T']} * 8) * ({P['T']} > 0)",
                     f"variable.size * 0.9 * math.min(1, 0.4 + {P['T']} * 8) * ({P['T']} > 0)"], "facing_camera_mode": "lookat_y",
            "uv": {"texture_width": 192, "texture_height": 128, "uv": [FRAME, "math.floor(variable.particle_random_4 * 3.99) * 32"], "uv_size": [32, 32]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1 - {C}) * 8, 0, 1)"]}}), "bw_jj_fireball", "particles_alpha")
    put("bw:jjr_ball", dict(once, **life, **{                            # the fireball's blobs of fire (the Ember Dagger's flare)
        "minecraft:particle_motion_parametric": {"relative_position": BLAST_POS},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-90, 90)"},
        "minecraft:particle_appearance_billboard": {
            "size": [f"variable.size * math.min(1, 0.5 + {P['T']} * 10) * (1 - 0.3 * {C}) * ({P['T']} > 0)"] * 2, "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 192, "texture_height": 128, "uv": [FRAME, "math.floor(variable.particle_random_4 * 3.99) * 32"], "uv_size": [32, 32]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1 - {C}) * 8, 0, 1)"]}}), "bw_jj_fireball")
    put("bw:jjr_puff", dict(once, **life, **{
        "minecraft:particle_motion_parametric": {"relative_position": BLAST_POS},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size * math.min(1, 0.3 + {P['T']} * 5) * (0.5 + 1.3 * {C}) * ({P['T']} > 0)"] * 2, "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 128, "texture_height": 32, "uv": [f"math.floor({C} * 3.99) * 32", 0], "uv_size": [32, 32]}},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-40, 40)"},
        "minecraft:particle_appearance_tinting": {"color": [f"0.95 + 0.05 * math.clamp(({C} - 0.25) * 2.5, 0, 1)", f"0.68 + 0.32 * math.clamp(({C} - 0.25) * 2.5, 0, 1)",
                                                            f"0.6 + 0.4 * math.clamp(({C} - 0.25) * 2.5, 0, 1)", f"math.clamp((1 - {C}) * 30, 0, 1)"]}}), "bw_jj_puff", "particles_alpha")
    put("bw:jjr_shock", {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.d0 + variable.life"},
        "minecraft:particle_appearance_billboard": {
            "size": ["variable.size * (1 - math.pow(1 - math.clamp((variable.particle_age - variable.d0) / variable.life, 0, 1), 3)) * (variable.particle_age > variable.d0)"] * 2,
            "facing_camera_mode": "emitter_transform_xz", "uv": {"texture_width": 512, "texture_height": 128,
            "uv": ["math.floor(math.clamp((variable.particle_age - variable.d0) / variable.life, 0, 0.999) * 4) * 128", 0], "uv_size": [128, 128]}}}, "bw_jj_shock")
    put("bw:jjr_scorch", {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.d0 + variable.life"},
        "minecraft:particle_appearance_billboard": {
            "size": ["variable.size * 0.5 * math.min(1, 0.55 + (variable.particle_age - variable.d0) * 6) * (variable.particle_age > variable.d0)"] * 2,
            "facing_camera_mode": "emitter_transform_xz", "uv": {"texture_width": 256, "texture_height": 64,
            "uv": ["math.floor(math.clamp((variable.particle_age - variable.d0) / variable.life, 0, 0.999) * 4) * 64", 0], "uv_size": [64, 64]}}}, "bw_jj_scorch", "particles_alpha")
    put("bw:jjr_lick", {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {
            "size": ["variable.size * 0.33 * math.min(1, variable.particle_age * 8) * math.min(1, (variable.life - variable.particle_age) * 3)",
                     "variable.size * 0.5 * math.min(1, variable.particle_age * 8) * math.min(1, (variable.life - variable.particle_age) * 3)"],
            "facing_camera_mode": "lookat_y", "uv": {"texture_width": 64, "texture_height": 24,
                "uv": ["math.mod(math.floor(variable.particle_age * 11 + variable.particle_random_1 * 4), 4) * 16", 0], "uv_size": [16, 24]}},
        "minecraft:particle_initial_spin": {"rotation": "variable.particle_random_2 * 30 - 15"},
        "minecraft:particle_appearance_tinting": {"color": ["1 - 0.55 * math.clamp((variable.particle_age / variable.life - 0.6) * 2.5, 0, 1)",
            "1 - 0.8 * math.clamp((variable.particle_age / variable.life - 0.6) * 2.5, 0, 1)", "1 - 0.85 * math.clamp((variable.particle_age / variable.life - 0.6) * 2.5, 0, 1)", 1]}},
        "bw_jj_lick", "particles_alpha")
    put("bw:jjr_suck", {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": "variable.d", "surface_only": True, "direction": "inwards"},
        "minecraft:particle_initial_speed": "variable.d / variable.life",
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": ["0.06", "variable.len"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01},
            "uv": {"texture_width": 8, "texture_height": 32, "uv": [0, 0], "uv_size": [8, 32]}}}, "bw_jj_suck", "particles_alpha")
    put("bw:jjr_core", {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {
            "size": ["variable.size * math.sin(math.min(1, variable.particle_age / variable.life) * 180) * (1 + variable.particle_age * 4)"] * 2,
            "facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 32, "texture_height": 32, "uv": [0, 0], "uv_size": [32, 32]}}}, "bw_jj_core")
    put("bw:jjr_heart", {"minecraft:emitter_rate_instant": {"num_particles": 2}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.075},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-500, 500)"},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size * 0.5 * (0.9 + 0.2 * variable.particle_random_1)"] * 2, "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 64, "texture_height": 32, "uv": [0, 0], "uv_size": [32, 32]}}}, "bw_jj_heart", "particles_alpha")
    put("bw:jjr_halo", {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": 0.075},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size * 0.5"] * 2, "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 64, "texture_height": 32, "uv": [32, 0], "uv_size": [32, 32]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, "variable.a"]}}, "bw_jj_heart")
    put("bw:jjr_streak", {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.4, "direction": "outwards"},
        "minecraft:particle_initial_speed": "variable.speed * (0.5 + 0.7 * variable.particle_random_1)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -11, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life * (0.6 + 0.6 * variable.particle_random_2)"},
        "minecraft:particle_appearance_billboard": {"size": ["0.06", "variable.len * (1 - variable.particle_age / variable.particle_lifetime * 0.6)"],
            "facing_camera_mode": "lookat_direction", "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01},
            "uv": {"texture_width": 8, "texture_height": 32, "uv": [0, 0], "uv_size": [8, 32]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, "math.clamp((1 - variable.particle_age / variable.particle_lifetime) * 2, 0, 1)"]}}, "bw_jj_streak")


# ---- the choreography (BP/scripts/jujak.js ring() emits exactly these) ----------------------------------------------
TICK = 0.05
RING_Y = 1.0                                     # (blocks above the foe's feet: the ring's centre)
X_TICK = round(TX / TICK)                        # the burst's tick
# every emission: (tick, kind, at (relative to the foe's feet), variables)
def choreography(seed=7):
    r = np.random.default_rng(seed); evs = []
    C = [0, RING_Y, 0]
    E_ = lambda t, kind, at, **v: evs.append((t, kind, list(at), v))
    for t in range(0, X_TICK):
        T = t * TICK
        if T < TS + TW:                                       # sparks and flakes thrown off the band as it whips round
            a = r.uniform(0, 360); rr = R0 if T < TS else R0 * (1 - (T - TS) / TW) + R_BALL * (T - TS) / TW
            p = [math.cos(math.radians(a)) * rr, RING_Y + r.uniform(-0.3, 0.3), math.sin(math.radians(a)) * rr]
            tng = [-math.sin(math.radians(a)), 0, math.cos(math.radians(a))]
            E_(t, "jj_flake", p, n=3, size=0.08, life=0.7, v=[tng[0] * 3 + p[0], 1.2, tng[2] * 3 + p[2]], j=1.2, rise=0.2)
            if t % 3 == 0: E_(t, "jjr_streak", p, n=3, speed=5, life=0.35, len=0.5)
        cs = ev(CORE["s"], T)
        if cs > 0.02:                                          # the heart: two crossed blobs of white fire and a glow round them
            E_(t, "jjr_heart", C, size=1.3 * cs * 2); E_(t, "jjr_halo", C, size=3.0 * cs * 2, a=round(0.3 + 0.3 * ev(sub("{x}"), T), 3))
        if T >= TS + TW + TH * 0.5:                            # coming loose: embers sucked into the heart from all round
            if t >= X_TICK - 3:                                # (the last 0.15 s: drawn in, dying as they reach it)
                E_(t, "jjr_suck", C, n=10, d=1.35, life=0.15, len=0.42)
    t0 = X_TICK
    E_(t0, "jjr_core", C, size=3.2, life=0.22)                                                  # the flash at its heart
    E_(t0, "jjr_ball", C, n=70, speed=12, k=6.5, size=0.8, life=0.45, hold=0.12, rise=1.0, d0=0, dd=0.04, ys=1, yb=0.15, r0=0.4)   # the fireball: a shell
    E_(t0 + 1, "jjr_ball", C, n=48, speed=7.5, k=5, size=1.05, life=0.55, hold=0.15, rise=1.6, d0=0, dd=0.05, ys=0.9, yb=0.2, r0=0.3)
    E_(t0 + 3, "jjr_ball", C, n=24, speed=3.5, k=3, size=1.25, life=0.65, hold=0.22, rise=2.2, d0=0, dd=0.05, ys=0.8, yb=0.2, r0=0.2)
    E_(t0, "jjr_shock", [0, 0.06, 0], size=7.6, life=0.25, d0=0)                                   # the shock over the ground
    E_(t0, "jjr_shock", [0, 0.08, 0], size=5.5, life=0.3, d0=0.08)
    E_(t0, "jjr_blast", [0, 0.15, 0], n=26, speed=15, k=5.5, size=0.5, life=0.3, hold=0.04, rise=1.2, d0=0, dd=0.1, ys=0.06, yb=0.04, r0=0.8)   # flames racing out low
    E_(t0, "jjr_streak", C, n=46, speed=15, life=0.9, len=0.9)                                    # embers flung every way
    for k in range(5):                                                                             # white fire flickering deep inside it
        E_(t0 + k, "jjr_heart", [r.uniform(-0.3, 0.3), RING_Y + r.uniform(-0.2, 0.3), r.uniform(-0.3, 0.3)], size=2 * (1.0 - 0.13 * k))
    E_(t0 + 1, "jjr_ball", C, n=12, speed=5, k=5, size=0.55, life=0.5, hold=-0.35, rise=1.5, d0=0, dd=0.05, ys=0.9, yb=0.2, r0=0.3)   # dark pockets between the lobes
    E_(t0 + 6, "jjr_puff", [0, RING_Y + 0.95, 0], n=14, speed=2.2, k=2.5, size=0.63, life=0.75, rise=3.2, d0=0, dd=0.15, ys=0.45, yb=0.6, r0=0.5)   # and the smoke it leaves
    E_(t0 + 12, "jjr_puff", [0, RING_Y + 1.2, 0], n=7, speed=1.2, k=2, size=0.5, life=0.9, rise=3.6, d0=0, dd=0.3, ys=0.3, yb=1.0, r0=0.3)   # thinning up into a column
    E_(t0 + 3, "jjr_scorch", [0, 0.03, 0], size=5.6, life=1.8, d0=0)                             # the ground scorched, cracks glowing
    for k in range(11):                                                                            # and small fires left on it
        a = r.uniform(0, 2 * math.pi); d = r.uniform(0.7, 2.6); big = k < 3
        E_(t0 + 5 + k % 6, "jjr_lick", [math.cos(a) * d, 0.0, math.sin(a) * d], size=(1.0 if big else r.uniform(0.45, 0.6)), life=round(1.05 + 0.4 * r.random() - 0.04 * (k % 6), 3))
    for k in range(5):                                                                             # the stem of the smoke column, rooted in the blast
        E_(t0 + 12 + 3 * k, "jjr_puff", [r.uniform(-0.2, 0.2), 0.4, r.uniform(-0.2, 0.2)], n=1, speed=0.3, k=2, size=0.34, life=0.8, rise=2.0, d0=0, dd=0, ys=0, yb=1, r0=0)
    E_(t0 + 10, "jj_flake", [-2, 0.2, -2], n=22, size=0.08, life=1.6, a=[4, 0, 0], b=[0, 0, 4], v=[0, 1.4, 0], j=1.5, rise=0.4)   # embers drifting up
    E_(t0 + 2, "jj_flake", [-2.5, 0.3, -2.5], n=40, size=0.09, life=1.4, a=[5, 0, 0], b=[0, 0, 5], v=[0, 3.5, 0], j=4, rise=-1.5)
    return evs


# ---- the preview ---------------------------------------------------------------------------------------------------
class _Rand:
    """The random numbers a particle is given (particle_random_1..4)."""
    def __init__(self, seed): self.r = np.random.default_rng(seed)


def spawn(ev, seed=3):
    """Every particle of every emission, with what it needs to be placed at any moment."""
    r = np.random.default_rng(seed); out = []
    for t, kind, at, v in ev:
        n = int(v.get("n", 1))
        for _ in range(n):
            out.append(dict(t=t * TICK, kind=kind, at=np.array(at, float), v=v, r=r.random(4), seed=int(r.integers(1 << 30))))
    return out


def place(q, now):
    """Where the particle is, how big, its colour multiplier and alpha (None: not there). The same sums as its json."""
    age = now - q["t"]; v = q["v"]; r1, r2, r3, r4 = q["r"]
    if age < 0: return None
    kind = q["kind"]
    if kind in ("jjr_blast", "jjr_puff", "jjr_ball"):
        D = v.get("d0", 0) + v.get("dd", 0) * r4; T = max(0.0, age - D); life = v["life"] * (0.8 + 0.4 * r3)
        if age > D + life or T <= 0: return None
        Cc = min(1, T / v["life"]); phi = math.radians(r1 * 360); cz = r2 * 2 - 1; sz = math.sqrt(1 - cz * cz)
        S = (1 - math.exp(-v["k"] * T)) / v["k"] * v["speed"] * (0.65 + 0.55 * r3) + v["r0"]
        pos = q["at"] + [sz * math.cos(phi) * S, (cz * v["ys"] + v["yb"]) * S + 0.5 * v["rise"] * T * T, sz * math.sin(phi) * S]
        hold = v.get("hold", 0); Cf = min(0.999, max(0, (T - hold) / (v["life"] - hold) * (0.7 + 0.6 * r3)))
        if kind == "jjr_ball":
            g = min(1, 0.5 + T * 10) * (1 - 0.3 * Cc)
            return pos, (v["size"] * g, v["size"] * g), None, min(1, (1 - Cc) * 8), Cf
        if kind == "jjr_blast":
            g = min(1, 0.4 + T * 8)
            return pos, (v["size"] * 1.2 * g, v["size"] * 0.9 * g), None, min(1, (1 - Cc) * 8), Cf
        w_ = min(1, max(0, (Cc - 0.25) * 2.5))
        return pos, (v["size"] * min(1, 0.3 + T * 5) * (0.5 + 1.3 * Cc),) * 2, (0.95 + 0.05 * w_, 0.68 + 0.32 * w_, 0.6 + 0.4 * w_), min(1, (1 - Cc) * 30), Cc
    if kind == "jjr_lick":
        if age > v["life"]: return None
        g = min(1, age * 8) * min(1, (v["life"] - age) * 3); w_ = min(1, max(0, (age / v["life"] - 0.6) * 2.5))
        return q["at"], (v["size"] * 0.33 * g, v["size"] * 0.5 * g), (1 - 0.55 * w_, 1 - 0.8 * w_, 1 - 0.85 * w_), 1, age
    if kind == "jjr_suck":
        if age > v["life"]: return None
        d = q.setdefault("dir", (lambda u: u / np.linalg.norm(u))(np.random.default_rng(q["seed"]).normal(size=3)))
        pos = q["at"] + d * v["d"] * (1 - age / v["life"])
        return pos, v["len"], -d, 1, 0.1
    if kind == "jjr_scorch":
        c = min(1, max(0, (age - v["d0"]) / v["life"]))
        if age < v["d0"] or age > v["d0"] + v["life"]: return None
        return q["at"], v["size"] * 0.5 * min(1, 0.55 + (age - v["d0"]) * 6), None, 1, c
    if kind == "jjr_shock":
        c = min(1, max(0, (age - v["d0"]) / v["life"]))
        if age < v["d0"] or age > v["d0"] + v["life"]: return None
        return q["at"], v["size"] * (1 - (1 - c) ** 3), None, 1, c
    if kind in ("jjr_heart", "jjr_halo"):
        if age > 0.075: return None
        return q["at"], v["size"] * 0.5 * ((0.9 + 0.2 * r1) if kind == "jjr_heart" else 1), None, v.get("a", 1), 0
    if kind == "jjr_core":
        if age > v["life"]: return None
        c = age / v["life"]; return q["at"], v["size"] * math.sin(math.pi * c) * (1 + age * 4), None, 1, c
    if kind == "jjr_streak":
        life = v["life"] * (0.6 + 0.6 * r2)
        if age > life: return None
        d = q.setdefault("dir", (lambda u: u / np.linalg.norm(u))(np.random.default_rng(q["seed"]).normal(size=3)))
        sp = v["speed"] * (0.5 + 0.7 * r1); k = 1.2
        vel0 = d * sp; e = math.exp(-k * age)
        pos = q["at"] + d * 0.4 + vel0 * (1 - e) / k + np.array([0, -11, 0]) * (age / k - (1 - e) / (k * k))
        vel = vel0 * e + np.array([0, -11, 0]) * (1 - e) / k
        return pos, v["len"] * (1 - age / life * 0.6), vel, min(1, (1 - age / life) * 2), age / life
    # the Ember Dagger's own flames and flakes (tools/jujak.py)
    D = v.get("d0", 0); T = max(0.0, age - D); life = v["life"] * (0.8 + 0.4 * r4)
    if age > D + life: return None
    Cc = min(1, T / v["life"]); S = (1 - math.exp(-3 * T)) / 3
    a, b, vv, j = np.array(v.get("a", [0, 0, 0]), float), np.array(v.get("b", [0, 0, 0]), float), np.array(v.get("v", [0, 0, 0]), float), v.get("j", 0)
    jit = np.array([math.cos(math.radians(r3 * 360)), r4 - 0.3, math.sin(math.radians(r3 * 360))])
    pos = q["at"] + a * r1 + b * r2 + (vv + j * jit) * S + np.array([0, 0.5 * v.get("rise", 0) * T * T, 0])
    grow = (1 - 0.55 * Cc) * (0.7 + 0.6 * r2)
    size = v["size"] * grow * (1.0 if kind == "jj_flake" else 1.0)
    tint = (1 - 0.45 * Cc ** 1.5, 1 - 0.78 * Cc ** 1.5, 1 - 0.88 * Cc ** 1.5)
    if kind == "jj_flake": return pos, (size, size), tint, min(1, (1 - Cc) * 3), Cc
    return pos, (size * 0.33, size * 0.5), tint, min(1, (1 - Cc) * 3), Cc


class Cam:
    def __init__(self, eye, at, W, H, fov=1.1):
        self.e = np.array(eye, float); f = np.array(at, float) - self.e; self.f = f / np.linalg.norm(f)
        r = np.cross([0, 1.0, 0], self.f); self.r = r / np.linalg.norm(r); self.u = np.cross(self.f, self.r)
        self.W, self.H, self.F = W, H, W / 2 / math.tan(fov / 2)

    def proj(self, P):
        d = np.asarray(P, float) - self.e; z = d @ self.f
        return self.W / 2 + (d @ self.r) / z * self.F, self.H / 2 - (d @ self.u) / z * self.F, z


def backdrop(cam):
    W, H = cam.W, cam.H; yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dirs = cam.f[None, None] + ((xx - W / 2) / cam.F)[..., None] * cam.r + (-(yy - H / 2) / cam.F)[..., None] * cam.u
    img = np.zeros((H, W, 3)); sky = np.clip(dirs[..., 1] * 2 + 0.3, 0, 1)[..., None]
    img[:] = np.array([120, 160, 230]) * (1 - sky) + np.array([150, 185, 240]) * sky
    tg = np.where(dirs[..., 1] < -1e-6, -cam.e[1] / np.minimum(dirs[..., 1], -1e-6), 1e9); hit = tg < 1e8
    gp = cam.e + dirs * tg[..., None]
    chk = ((np.floor(gp[..., 0]) + np.floor(gp[..., 2])) % 2)[..., None]
    img[hit] = (np.array([84, 122, 56]) + chk * np.array([8, 10, 6]))[hit]
    return img


_TEX = {}


def ptex(name, fw, fh, n, folder=None):
    if name not in _TEX:
        path = os.path.join(folder or os.path.join("RP", "textures", "particle"), f"{name}.png")
        im = Image.open(path).convert("RGBA")
        _TEX[name] = [im.crop((k * fw, 0, (k + 1) * fw, fh)) for k in range(n)]
    return _TEX[name]


def foe(d, cam):
    for (c0, c1, cc) in (((-0.3, 0, -0.15), (0.3, 1.4, 0.15), (60, 110, 60)), ((-0.25, 1.4, -0.25), (0.25, 1.9, 0.25), (90, 140, 80))):
        P = [cam.proj((x, y, z)) for x in (c0[0], c1[0]) for y in (c0[1], c1[1]) for z in (c0[2], c1[2])]
        xs, ys = [p[0] for p in P], [p[1] for p in P]; d.rectangle((min(xs), min(ys), max(xs), max(ys)), fill=cc)


PREV = None        # (folder with the burst's own textures, painted for the preview)


def _own():
    global PREV
    if PREV is None:
        import tempfile
        PREV = tempfile.mkdtemp()
        _save(np.concatenate([_paint_puff(k) for k in range(4)], 1), os.path.join(PREV, "bw_jj_puff.png"))
        _save(np.concatenate([_paint_shock(k) for k in range(4)], 1), os.path.join(PREV, "bw_jj_shock.png")); _save(_paint_core(), os.path.join(PREV, "bw_jj_core.png"))
        _save(np.concatenate([_paint_heart(), _paint_halo()], 1), os.path.join(PREV, "bw_jj_heart.png"))
        _save(np.concatenate([_paint_scorch(k) for k in range(4)], 1), os.path.join(PREV, "bw_jj_scorch.png")); _save(np.concatenate([_paint_lick(k) for k in range(4)], 1), os.path.join(PREV, "bw_jj_lick.png"))
        _save(np.concatenate([np.concatenate([_paint_fireball(f, v) for f in range(6)], 1) for v in range(4)], 0), os.path.join(PREV, "bw_jj_fireball.png"))
        _save(_paint_streak(), os.path.join(PREV, "bw_jj_streak.png")); _save(_paint_suck(), os.path.join(PREV, "bw_jj_suck.png"))
    return PREV


def sprite_im(im, w, h, tint, alpha):
    im = im.resize((max(1, int(w)), max(1, int(h))), Image.NEAREST)
    arr = np.asarray(im, float).copy()
    if tint is not None: arr[..., :3] *= np.array(tint)
    arr[..., 3] *= alpha
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def render(cam, T, parts, frame_k):
    base = Image.fromarray(backdrop(cam).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(base)
    foe(d, cam)
    C = np.array([0, RING_Y, 0])
    items = []                                    # (depth, kind, data)
    hot = T > TS + TW + TH
    tex = np.asarray(band_texture(frame_k % FRAMES, hot), float)
    if T < TX + TE:
        for c, along, across, hl, hw, i in links_at(T):
            if hw < 0.004: continue
            for row0, sgn in ((0, 1), (BAND_H, -1)):
                for jj in range(0, BAND_H, 2):
                    for ii in range(0, LINK_W, 2):
                        texel = tex[row0 + jj:row0 + jj + 2, i * LINK_W + ii:i * LINK_W + ii + 2].reshape(-1, 4)
                        on = texel[:, 3] > 128
                        if on.sum() < 2: continue
                        col = tuple(int(v) for v in texel[on, :3].mean(0))
                        a0, a1 = -hl + 2 * hl * ii / LINK_W, -hl + 2 * hl * (ii + 2) / LINK_W
                        b0, b1 = hw - 2 * hw * jj / BAND_H, hw - 2 * hw * (jj + 2) / BAND_H
                        P_ = [C + c + along * a + across * b for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
                        S = [cam.proj(p) for p in P_]
                        if min(s[2] for s in S) < 0.2: continue
                        if np.dot(np.cross(along, across) * sgn, cam.e - (C + c)) < 0: continue
                        items.append((sum(s[2] for s in S) / 4, 0, ([(s[0], s[1]) for s in S], col)))
    own = _own()
    FL = ptex("bw_el_flame", 32, 48, 8); FK = ptex("bw_el_f_ember0", 16, 16, 6)
    FB = Image.open(os.path.join(own, "bw_jj_fireball.png")).convert("RGBA")
    PF = ptex("bw_jj_puff", 32, 32, 4, own); SHS = ptex("bw_jj_shock", 128, 128, 4, own)
    SC = ptex("bw_jj_scorch", 64, 64, 4, own); LK = ptex("bw_jj_lick", 16, 24, 4, own)
    HE, HA = ptex("bw_jj_heart", 32, 32, 2, own);    CO = ptex("bw_jj_core", 32, 32, 1, own)[0]; ST = ptex("bw_jj_streak", 8, 32, 1, own)[0]
    for q in parts:
        pl = place(q, T)
        if pl is None: continue
        x, y, z = cam.proj(pl[0])
        if z < 0.3: continue
        items.append((z + (1000 if q["kind"] in ("jjr_scorch", "jjr_shock") else 0), 1, (q, pl, x, y)))
    items.sort(key=lambda it: -it[0])
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    flash = 0
    for z, kind, data in items:
        if kind == 0:
            pts, col = data; d.polygon(pts, fill=col); continue
        q, pl, x, y = data; k = q["kind"]; age = T - q["t"]
        if k == "jjr_scorch":                                               # flat on the ground, a grid of its texels
            pos, size, _, alpha, c = pl
            pic = np.asarray(SC[min(3, int(c * 4))], float); n = pic.shape[0]; dr = ImageDraw.Draw(base)
            for gy in range(0, n):
                for gx in range(0, n):
                    tx_ = pic[gy, gx]
                    if tx_[3] < 128: continue
                    u0, v0, u1, v1 = (gx / n * 2 - 1) * size, (gy / n * 2 - 1) * size, ((gx + 1) / n * 2 - 1) * size, ((gy + 1) / n * 2 - 1) * size
                    S_ = [cam.proj(pos + np.array([uu, 0, vv])) for uu, vv in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
                    if min(s_[2] for s_ in S_) < 0.3: continue
                    dr.polygon([(s_[0], s_[1]) for s_ in S_], fill=tuple(int(x_) for x_ in tx_[:3]))
            continue
        if k == "jjr_shock":                                                # flat on the ground: its picture laid down, as an annulus
            pos, size, _, alpha, c = pl
            pic = np.asarray(SHS[min(3, int(c * 4))], float); n = pic.shape[0]; cc = (n - 1) / 2
            for kk in range(128):
                a0, a1 = 2 * math.pi * kk / 128, 2 * math.pi * (kk + 1) / 128
                for r0_, r1_ in ((0.89, 0.915), (0.915, 0.94), (0.94, 0.97)):
                    rm, am = (r0_ + r1_) / 2, (a0 + a1) / 2
                    tx_ = pic[int(cc + math.sin(am) * rm * cc), int(cc + math.cos(am) * rm * cc)]
                    if tx_[3] < 128: continue
                    P_ = [pos + np.array([math.cos(aa) * rr * size, 0, math.sin(aa) * rr * size]) for aa, rr in ((a0, r0_), (a1, r0_), (a1, r1_), (a0, r1_))]
                    S_ = [cam.proj(p_) for p_ in P_]
                    if min(s_[2] for s_ in S_) < 0.3: continue
                    col = tuple(int(v_) for v_ in tx_[:3]) + (int(255 * alpha),)
                    ImageDraw.Draw(base, "RGBA").polygon([(s_[0], s_[1]) for s_ in S_], fill=col)
            continue
        if k in ("jjr_heart", "jjr_halo"):
            pos, size, _, alpha, c = pl; px = size * cam.F / z
            if px < 2: continue
            pic = HE.rotate((q["seed"] % 360) + T * 500 * (q["r"][1] * 2 - 1)) if k == "jjr_heart" else HA
            im = sprite_im(pic, px, px, None, alpha); base.alpha_composite(im, (int(x - px / 2), int(y - px / 2))); continue
        if k == "jjr_core":
            pos, size, _, alpha, c = pl; px = size * cam.F / z
            if px < 2: continue
            im = sprite_im(CO, px, px, None, 1); base.alpha_composite(im, (int(x - px / 2), int(y - px / 2)))
            flash = max(flash, 1 - c); continue
        if k == "jjr_suck":                                                   # (its head, toward the core, bright; its tail dim)
            pos, ln, vel, alpha, c = pl
            vn = vel / (np.linalg.norm(vel) + 1e-6)
            for kk in range(4):
                p0, p1 = cam.proj(pos - vn * ln * kk / 4), cam.proj(pos - vn * ln * (kk + 1) / 4)
                if min(p0[2], p1[2]) < 0.3: continue
                col = tuple(int(v_) for v_ in ramp(EMBER, np.array([kk / 4]))[0])
                d.line([(p0[0], p0[1]), (p1[0], p1[1])], fill=col, width=max(1, int(0.09 * (1 - 0.2 * kk) * cam.F / z)))
            continue
        if k == "jjr_streak":
            pos, ln, vel, alpha, c = pl
            vn = vel / (np.linalg.norm(vel) + 1e-6); tail = pos - vn * ln
            (x2, y2, z2) = cam.proj(tail)
            if z2 < 0.3: continue
            col = tuple(int(v_) for v_ in ramp(EMBER, np.array([min(1, c * 1.2 + 0.1)]))[0])
            d.line([(x, y), (x2, y2)], fill=col, width=max(1, int(0.06 * cam.F / z)))
            continue
        pos, (hw_, hh_), tint, alpha, c = pl
        if k == "jjr_puff":
            fr = PF[min(3, int(c * 3.99))]; wpx = hpx = hw_ * 2 * cam.F / z
        elif k in ("jjr_ball", "jjr_blast"):
            f_, v_ = min(5, int(c * 5.99)), min(3, int(q["r"][3] * 3.99))
            fr = FB.crop((f_ * 32, v_ * 32, f_ * 32 + 32, v_ * 32 + 32))
            fr = fr.rotate(q["seed"] % 360) if k == "jjr_ball" else fr
            wpx, hpx = hw_ * 2 * cam.F / z, hh_ * 2 * cam.F / z
        elif k == "jjr_lick":
            fr = LK[(int(age * 12) + q["seed"]) % 4]; wpx, hpx = hw_ * 2 * cam.F / z, hh_ * 2 * cam.F / z
            y -= hpx * 0.5                                                      # (standing on its root)
        elif k == "jj_flake":
            fr = FK[q["seed"] % 6]; wpx = hpx = hw_ * 2 * cam.F / z
        else:
            fr = FL[(int(max(0, age) * 15) + q["seed"]) % 8]; wpx, hpx = hw_ * 2 * cam.F / z, hh_ * 2 * cam.F / z
        if hpx < 2: continue
        im = sprite_im(fr, wpx, hpx, tint, alpha)
        ox, oy = int(x - im.width / 2), int(y - im.height / 2)
        if -im.width < ox < cam.W and -im.height < oy < cam.H:
            base.alpha_composite(im, (max(0, ox), max(0, oy)), (max(0, -ox), max(0, -oy)))
    from PIL import ImageFilter
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
    if T >= TX and T < TX + 0.11:                                           # the wielder's screen flash (camera fade), two frames
        k = (T - TX) / 0.11
        base.alpha_composite(Image.new("RGBA", base.size, (255, 244, 208, int(225 * (1 - k) ** 1.5))))
    return base.convert("RGB")


VIEWS = {"third": dict(eye=(-1.6, 3.4, -6.8), at=(0, 1.2, 0)), "wide": dict(eye=(8.5, 3.4, -6.5), at=(0, 1.6, 0))}


def run(times, view, W=400, H=280, every=False):
    parts = spawn(choreography()); shots = {}
    ticks = range(X_TICK + 48) if every else sorted({round(t / TICK) for t in times})
    for tick in ticks:
        shots[tick] = render(Cam(W=W, H=H, **VIEWS[view]), tick * TICK, parts, tick)
    return shots


def phase(t):
    return "spin" if t < TS else "wind" if t < TS + TW else "hold" if t < TS + TW + TH else "loose" if t < TX else "BURST"


def sheet(path, times):
    font = ImageFont.load_default()
    W, H = 400, 280
    out = Image.new("RGB", (W * len(times), (H + 18) * len(VIEWS)), (255, 255, 255)); d = ImageDraw.Draw(out)
    for vi, v in enumerate(VIEWS):
        shots = run(times, v, W, H)
        for j, t in enumerate(times):
            out.paste(shots[round(t / TICK)], (W * j, (H + 18) * vi + 18))
            d.text((W * j + 6, (H + 18) * vi + 3), f"{v}  {t:.2f}s  {phase(t)}", fill=(0, 0, 0), font=font)
    out.save(path)


def gif(path, view="third", W=400, H=280):
    shots = run([], view, W, H, every=True)
    fr = [shots[k].quantize(colors=220, method=Image.Quantize.MEDIANCUT) for k in sorted(shots)]
    fr[0].save(path, save_all=True, append_images=fr[1:], duration=100, loop=0)       # (half speed)


def keyframes(path, times, view="third", W=640, H=440):
    shots = run(times, view, W, H)
    font = ImageFont.load_default()
    cols = 3; rows = (len(times) + cols - 1) // cols
    out = Image.new("RGB", (W * cols, (H + 18) * rows), (255, 255, 255)); d = ImageDraw.Draw(out)
    for j, t in enumerate(times):
        x, y = W * (j % cols), (H + 18) * (j // cols)
        out.paste(shots[round(t / TICK)], (x, y + 18)); d.text((x + 6, y + 3), f"{t:.2f}s  {phase(t)}", fill=(0, 0, 0), font=font)
    out.save(path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "previews/jujak_ring.png"
    sheet(out, [0.10, 0.30, 0.50, 0.75, 0.95, 1.10, 1.25, 1.40, 1.50, 1.55, 1.70, 2.00])
    if len(sys.argv) > 2: gif(sys.argv[2])
    if len(sys.argv) > 3: keyframes(sys.argv[3], [0.25, 0.60, 1.05, 1.25, 1.45, 1.50, 1.55, 1.65, 1.80, 2.00, 2.40, 2.90])
