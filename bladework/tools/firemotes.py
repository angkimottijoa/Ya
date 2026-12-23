"""The Vermilion Bird's fire in pieces (주작의 불 조각): what flies, falls and is flung about all through its art (BP/scripts/jujak.js).

One sheet of eight drawings, each burning up over eight frames, in seven flat tones from white heat to ink: a hooked scrap of flame, a forked one,
a scrolled curl, a plume that burns away from its tip, a charred cinder, a dart of fire, a burst seen face on, and smoke lit from below.
And the ways they move, each an effect of one call that lets go many pieces, so that a great deal of fire costs the script very little:

  jf_scrap, jf_plume, jf_cinder   spread over a segment or a quad, let go in step (the same variables as jj_flame, tools/jujak.py)
  jf_burst    n pieces thrown out every way to `r`, slowing, then drawn up by `up`
  jf_ring     n flames running out over the ground from r0 to r1
  jf_vortex   a whirl: n pieces over `dur` seconds, circling at `w` deg/s, r out, up to h
  jf_fall     plumes and cinders coming down, swaying, over a disc `r` from as high as h, n over `dur`
  jf_smoulder small flames and embers rising off a disc `r` of ground, n over `dur`
  jf_spark    n darts flung out at `sp` blocks/s, falling
  jf_rose     one great burst, `size` its half width;  jf_smoke  n rolls of smoke going up

    python3 tools/firemotes.py out.png      # the sheet
"""
import json, math, os, sys
import numpy as np
from PIL import Image

C, FR, KINDS = 48, 8, 8
RAMP = np.array([(62, 8, 6), (150, 22, 4), (226, 52, 16), (255, 112, 20), (255, 164, 40), (255, 212, 80), (255, 244, 190)], np.uint8)      # (the inks of the painted cuts, tools/elements.py)
Y, X = np.mgrid[0:C, 0:C]; X = (X + 0.5) / C * 2 - 1; Y = 1 - (Y + 0.5) / C * 2

def _noise(seed, n):
    g = np.random.default_rng(seed).random((n + 1, n + 1)); u = np.linspace(0, n - 1e-6, C); i = u.astype(int); f = u - i; f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f; b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f; return a * (1 - f[:, None]) + b * f[:, None]

def _stroke(P, W, hot=(1.0, 0.35)):
    """A tongue along the points P, W wide at each: (height over its edge, heat 0..1: most at its spine, falling off along it)."""
    h = np.full((C, C), -9.0); q = np.zeros((C, C)); n = len(P)
    for k, ((x, y), w) in enumerate(zip(P, W)):
        d = np.hypot(X - x, Y - y); h = np.maximum(h, w - d); u = k / (n - 1); q = np.maximum(q, np.clip(1 - d / max(w, 1e-3), 0, 1) ** 0.75 * (hot[0] * (1 - u) + hot[1] * u))
    return h, q

def _join(parts): return np.max([p[0] for p in parts], 0), np.max([p[1] for p in parts], 0)

def draw(kind, f, RAMP=RAMP):
    """RGBA of one frame."""
    a = f / (FR - 1); s = np.linspace(0, 1, 34); n1, n2 = _noise(kind * 9 + 1, 6), _noise(kind * 9 + 2, 12); eat = np.roll(n1 * 0.65 + n2 * 0.35, -f * 2, 0); thin = 1 - 0.55 * a ** 1.6; cool = 0.40 * a ** 1.4; bite = 0.0; ph = f * 0.8
    if kind == 0:                                                               # a hooked scrap: fat at the foot, whipped over at the tip
        P = [(-0.24 + 0.5 * math.sin(2.7 * t + 0.2 + 0.25 * math.sin(ph)) * t ** 0.8 + 0.12 * t, -0.62 + 1.45 * t - 0.42 * max(0, t - 0.75)) for t in s]; h, q = _join([_stroke(P, thin * (0.05 + 0.33 * np.sin(np.pi * np.clip(s * 0.86 + 0.2, 0, 1)) ** 1.25), (1.05, 0.3)),
            _stroke([(-0.42 - 0.2 * t, -0.3 + 0.62 * t + 0.1 * a) for t in s], thin * 0.15 * (1 - s) ** 0.7 + 0.01, (0.6, 0.2)), _stroke([(0.5 + 0.05 * f / 7, 0.18 + 0.3 * a)] * 2, [0.075 * (1 - a * 0.6)] * 2, (0.8, 0.8))]); bite = 0.44
    elif kind == 1:                                                             # a forked one
        w = math.sin(ph) * 0.06; h, q = _join([_stroke([(0.02 + 0.34 * t + 0.22 * math.sin(4 * t + w * 5) * t, -0.66 + 1.5 * t) for t in s], thin * (0.03 + 0.3 * np.sin(np.pi * np.clip(s * 0.8 + 0.24, 0, 1)) ** 1.4), (1.05, 0.3)),
            _stroke([(-0.02 - 0.55 * t ** 1.2 + 0.14 * math.sin(5 * t), -0.6 + 1.12 * t) for t in s], thin * (0.02 + 0.24 * np.sin(np.pi * np.clip(s * 0.82 + 0.2, 0, 1)) ** 1.3), (0.9, 0.25)), _stroke([(-0.12 + w, 0.52 + 0.28 * a), (-0.1 + w, 0.62 + 0.3 * a)], [0.09, 0.03], (0.7, 0.4))]); bite = 0.44
    elif kind == 2:                                                             # the scroll of fire of the old prints: a tail that winds up in a curl
        th = np.linspace(-2.3, 4.6 - 0.9 * a, 150); r = np.interp(np.linspace(0, 1, 150), [0, 0.35, 1], [1.0, 0.56, 0.14]); P = [(0.14 + rr * math.cos(t) * 0.86, 0.08 + rr * math.sin(t) * 0.86) for t, rr in zip(th, r)]; u = np.linspace(0, 1, 150)
        h, q = _join([_stroke(P, thin * np.interp(u, [0, 0.3, 0.7, 1], [0.02, 0.17, 0.15, 0.07]), (0.7, 1.05)), _stroke([(-0.52 - 0.1 * t, 0.2 + 0.55 * t) for t in s], thin * 0.13 * (1 - s) + 0.008, (0.65, 0.2)), _stroke([(-0.06 - 0.16 * t, 0.58 + 0.32 * t) for t in s], thin * 0.13 * (1 - s) + 0.008, (0.65, 0.2))]); bite = 0.40
    elif kind == 3:                                                             # a plume, bowed; it burns from the tip down behind a white-hot front
        b = 0.24; cx = b * (1 - Y ** 2) - 0.12; x = X - cx; t = (Y + 0.92) / 1.84; w = 0.40 * np.interp(t, [0, 0.12, 0.2, 0.55, 0.85, 1], [0.05, 0.05, 0.45, 1.0, 0.72, 0.0]); barb = ((t * 11 - np.abs(x) * 5.5) % 1); w = w * np.where((barb < 0.22) & (np.abs(x) > 0.55 * w), 0.7, 1); h = np.where((t > 0) & (t < 1), w - np.abs(x), -1)
        q = 0.62 - 0.42 * np.abs(x) / 0.4 + np.where(barb < 0.36, -0.16, 0.05) - 0.12 * t; q = np.where(np.abs(x) < 0.045, 1.0, q); front = 1.08 - 1.0 * a + 0.16 * (n2 - 0.5); h = np.where(t > front, -1, h); q = np.where((t > front - 0.11) & (f > 0), 1.1, q); cool *= 0.35
    elif kind == 4:                                                             # a cinder: black, cracked, its edge alight
        g = 1 - 0.6 * a; poly = [(-0.8, 0.12), (-0.5, 0.4), (-0.05, 0.3), (0.3, 0.46), (0.82, 0.2), (0.6, -0.04), (0.7, -0.24), (0.2, -0.22), (-0.02, -0.4), (-0.34, -0.2), (-0.66, -0.26)]; m = np.zeros((C, C), bool); d = np.full((C, C), 9.0)
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            x0, y0, x1, y1 = x0 * g, y0 * g, x1 * g, y1 * g; m ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / ((y1 - y0) or 1e-9) + x0); k = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1); d = np.minimum(d, np.hypot(X - x0 - k * (x1 - x0), Y - y0 - k * (y1 - y0)))
        h = np.where(m, d + 0.07 * (n2 - 0.5), -1); lit = np.clip(0.55 - 0.55 * X - 0.45 * Y, 0, 1); q = 0.02 + 0.5 * lit * (n1 > 0.45) + 0.2 * lit; q = np.where(d < 0.12 * lit + 0.03, 0.2 + 0.72 * lit, q); cool = 0.3 * a
    elif kind == 5:                                                             # a dart: white head to the right, a tail that breaks up
        P = [(0.62 - 1.45 * t, 0.10 * math.sin(6 * t + ph) * t) for t in s]; h, q = _stroke(P, (0.02 + 0.17 * np.interp(s, [0, 0.1, 0.4, 1], [0.7, 1.0, 0.5, 0.0])) * (1 - 0.4 * a), (1.25, 0.1)); gap = (s * 0 + 1); h = np.where((np.sin(X * 17 + ph * 2) > 0.72 - 0.4 * a) & (X < 0.05), -1, h)
    elif kind == 6:                                                             # a burst, face on: tongues thrown out of a white heart, that opens and is gone
        parts = []; g = 1 - (1 - a) ** 2.2; R = 0.42 + 0.5 * g
        for k in range(13):
            A = k * 2 * math.pi / 13 + 0.1 * math.sin(k * 5); L = R * (0.72 + 0.28 * ((k * 5) % 4) / 3); r0 = 0.62 * g ** 1.5 * R; u = np.linspace(0, 1, 18); parts.append(_stroke([(math.cos(A + 0.55 * v * v) * (r0 + (L - r0) * v), math.sin(A + 0.55 * v * v) * (r0 + (L - r0) * v)) for v in u], (0.17 * (1 - u) ** 0.8 + 0.012) * (1 - 0.35 * a), (1.0, 0.3)))
        if a < 0.55: parts.append(_stroke([(0, 0)] * 2, [0.36 * (1 - a * 1.4)] * 2, (1.7, 1.7)))
        h, q = _join(parts); cool = 0.5 * a ** 1.4; bite = 0.42
    else:                                                                       # smoke, rolled in banks, the fire on its underside
        L = ((-0.46, -0.28, 0.36), (0.06, -0.34, 0.42), (0.52, -0.2, 0.32), (-0.2, 0.14, 0.46), (0.3, 0.16, 0.4), (0.06, 0.48, 0.28)); g = 0.78 + 0.22 * a; h = np.max([r * g - np.hypot(X - x * (1 + 0.2 * a), Y - y * (1 + 0.2 * a)) for x, y, r in L], 0)
        q = 0.30 - 0.42 * Y - 0.5 * np.clip(0.3 - h, 0, 0.3) + 0.35 * (n1 - 0.5)
        for x, y, rr, z in ((0.1, 0.06, 0.4, 1),): d = np.hypot(X - x, Y - y); an = (np.arctan2(Y - y, (X - x) * z) / 6.283) % 1; q = np.where((np.abs(d - rr * (0.35 + 0.65 * an)) < 0.045) & (an > 0.1), q - 0.24, q)
        q = np.clip(q, 0.0, 0.62); cool = 0.34 * a; h = np.where(0.55 * X - 0.62 * Y + 0.5 * (n1 - 0.5) + 0.22 * (n2 - 0.5) > 1.05 - 1.85 * a, -1, h)      # (the wind takes it from one side: no holes, which look like eyes)
    if bite and f: h = np.where(eat < bite * a ** 1.3 * 1.35, -0.2, h)
    on = h > 0; near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
    v = np.clip(q * 1.0 - cool + (n2 - 0.5) * 0.16, 0, 1.3); v = v + (0.07 * np.sin((X * 0.5 + Y) * 17 + 5 * n1 + ph) if kind in (0, 1) else 0); t = np.digitize(v, (0.07, 0.2, 0.36, 0.54, 0.73, 0.92)); t = np.maximum(t, 0 if kind in (4, 7) else 1); im = np.zeros((C, C, 4), np.uint8); im[on, :3] = RAMP[t][on]; im[on, 3] = 255; rim = near & ~on; im[rim, :3] = RAMP[0 if kind in (4, 7) or a > 0.6 else 1]; im[rim, 3] = 255
    im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def ink(im, dark, cut=60):
    """The line of the old prints: wherever a pale tone meets a much darker one, and round the whole, a stroke of ink (`dark`)."""
    a = im.astype(int); on = a[..., 3] > 0; lum = (a[..., :3] * (30, 59, 11)).sum(-1) / 100; o = im.copy(); line = np.zeros_like(on)
    for dy, dx in ((1, 0), (0, 1)):
        n, nl = np.roll(on, (-dy, -dx), (0, 1)), np.roll(lum, (-dy, -dx), (0, 1)); line |= on & n & (np.abs(nl - lum) > cut) & (lum < nl)
        line |= np.roll(on & n & (np.abs(nl - lum) > cut) & (nl < lum), (dy, dx), (0, 1))
    o[line, :3] = dark; e = np.zeros_like(on)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): e |= ~np.roll(on, d, (0, 1))
    o[on & e, :3] = dark; return o

def whole(im):
    """Only the one piece that hangs together: the loose bits beside it, which look like drops, are left out."""
    on = im[..., 3] > 0; left = on.copy(); best = np.zeros_like(on)
    while left.any():
        m = np.zeros_like(on); m[tuple(np.argwhere(left)[0])] = True
        while True:
            g = m.copy()
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): g |= np.roll(m, d, (0, 1))
            g &= on
            if (g == m).all(): break
            m = g
        left &= ~m; best = m if m.sum() > best.sum() else best
    o = im.copy(); o[~best] = 0; return o

def sheet():
    o = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        for f in range(FR): o[k * C:(k + 1) * C, f * C:(f + 1) * C] = (whole if k == 2 and f < 5 else lambda q: q)(ink(draw(k, f), RAMP[0], 70) if k != 6 else draw(k, f))
    return Image.fromarray(o, "RGBA")

V, R_ = "variable.", "variable.particle_random_"
AGE = "variable.particle_age"; U = "math.clamp(variable.particle_age/variable.particle_lifetime,0,1)"

def write(rp, set_="jf", tex="bw_firemotes", pic=None):
    """The sheet and the ways it moves, for one set of pieces (`pic`: another sheet laid out as this one is)."""
    from jujak import POS, D, C as BURNT
    (pic or sheet()).save(os.path.join(rp, "textures", "particle", tex + ".png"))
    def out(pid, comps): pid = pid.replace("jf_", set_ + "_"); json.dump({"format_version": "1.10.0", "particle_effect": {"description": {"identifier": f"bw:{pid}", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/" + tex}}, "components": comps}}, open(os.path.join(rp, "particles", pid + ".particle.json"), "w"), indent=1)
    def look(row, size, u=U, face="lookat_xyz", **k): return {"minecraft:particle_appearance_billboard": dict({"size": [size, size], "facing_camera_mode": face, "uv": {"texture_width": FR, "texture_height": KINDS, "uv": [f"math.min({FR - 1},math.floor({u}*{FR}))", row], "uv_size": [1, 1]}}, **k)}
    once = {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05}, "minecraft:emitter_shape_point": {}}
    over = {"minecraft:emitter_rate_steady": {"spawn_rate": "variable.n/variable.dur", "max_particles": 160}, "minecraft:emitter_lifetime_once": {"active_time": "variable.dur"}, "minecraft:emitter_shape_point": {}}
    life = {"minecraft:particle_lifetime_expression": {"max_lifetime": f"variable.life*(0.7+0.6*{R_}4)"}}
    at = lambda x, y, z: {"minecraft:particle_motion_parametric": {"relative_position": [x, y, z]}}
    spin = lambda a, r: {"minecraft:particle_initial_spin": {"rotation": f"math.random(-{a},{a})", "rotation_rate": f"math.random(-{r},{r})"}}
    THREE = f"math.floor({R_}3*2.99)"; swell = f"variable.size*(0.6+0.8*{R_}2)"
    seg = {**once, "minecraft:particle_lifetime_expression": {"max_lifetime": f"{D}+variable.life*(0.8+0.4*{R_}4)"}, "minecraft:particle_motion_parametric": {"relative_position": POS}}
    out("jf_scrap", {**seg, **spin(32, 70), **look(THREE, f"{swell}*(1-0.25*{BURNT})", BURNT)})
    out("jf_plume", {**seg, **spin(180, 110), **look(3, swell, BURNT)})
    out("jf_cinder", {**seg, **spin(180, 260), **look(4, swell, BURNT)})
    go = f"variable.r*(0.3+0.7*{R_}3)*(1-math.exp(-4.5*{AGE}))"; lev = f"({R_}2*(1-variable.lo)+variable.lo)"      # (its height on the ball: from `lo` up to 1)
    flat = f"math.sqrt(math.max(0,1-{lev}*{lev}))"
    out("jf_burst", {**once, **life, **spin(180, 160), **at(f"math.cos({R_}1*360)*{flat}*{go}", f"{lev}*{go}+0.5*variable.up*{AGE}*{AGE}", f"math.sin({R_}1*360)*{flat}*{go}"), **look(f"math.floor({R_}4*4.99)", f"{swell}*(1.1-0.4*{U})")})
    run = f"(variable.r0+(variable.r1-variable.r0)*(0.8+0.2*{R_}2)*(1-math.pow(1-{U},2)))"
    out("jf_ring", {**once, **life, **spin(16, 20), **at(f"math.cos({R_}1*360)*{run}", f"variable.size*0.6+variable.h*{R_}3*math.sin({U}*180)", f"math.sin({R_}1*360)*{run}"), **look(THREE, swell, face="lookat_y")})
    arm, wide = f"({R_}1*360+variable.w*{AGE}*(0.8+0.4*{R_}2))", f"variable.r*(0.6+0.4*{R_}3)*(1-variable.taper*{U})"
    out("jf_vortex", {**over, **life, **spin(40, 90), **at(f"math.cos({arm})*{wide}", f"variable.h*(0.45+0.55*{R_}2)*math.pow({U},1.25)", f"math.sin({arm})*{wide}"), **look(f"math.floor({R_}4*3.6)", f"{swell}*(1.15-0.5*{U})")})
    disc = f"variable.r*math.sqrt({R_}1)"; sway = f"math.sin({AGE}*170+{R_}2*360)"
    out("jf_fall", {**over, **life, **spin(180, 75), **at(f"math.cos({R_}3*360)*{disc}+0.45*{sway}", f"variable.h*(0.45+0.55*{R_}4)-variable.v*{AGE}*(0.7+0.6*{R_}2)-0.14*math.abs({sway})", f"math.sin({R_}3*360)*{disc}+0.35*math.cos({AGE}*140+{R_}2*360)"), **look(f"3+math.floor({R_}2*1.35)", swell)})
    out("jf_smoulder", {**over, **life, **spin(20, 30), **at(f"math.cos({R_}3*360)*{disc}+0.15*{sway}", f"variable.size*0.5+variable.h*{R_}2*{U}", f"math.sin({R_}3*360)*{disc}"), **look(f"math.floor({R_}4*3.4)", f"{swell}*(1-0.3*{U})", face="lookat_y")})
    out("jf_spark", {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05}, "minecraft:emitter_shape_point": {"direction": ["math.random(-1,1)", "math.random(variable.lo,1)", "math.random(-1,1)"]}, **life,
        "minecraft:particle_initial_speed": f"variable.sp*(0.45+0.55*{R_}1)", "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 1.3}, **look(5, f"{swell}*(1-0.35*{U})", face="lookat_direction", direction={"mode": "derive_from_velocity", "min_speed_threshold": 0.01})})
    out("jf_rubble", {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05}, "minecraft:emitter_shape_point": {"direction": ["math.random(-1,1)", "math.random(variable.lo,2)", "math.random(-1,1)"]}, **life, **spin(180, 260),
        "minecraft:particle_initial_speed": f"variable.sp*(0.45+0.55*{R_}1)", "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -20, 0], "linear_drag_coefficient": 0.3}, **look(f"math.floor({R_}3*1.99)", swell)})
    out("jf_rose", {**once, "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"}, **spin(180, 30), **at("0", "0", "0"), **look(6, f"variable.size*(0.75+0.25*{U})")})
    out("jf_smoke", {**once, **life, **spin(180, 24), **at(f"math.cos({R_}1*360)*variable.r*(0.9+{U})", f"variable.h*{R_}2*{U}", f"math.sin({R_}1*360)*variable.r*(0.9+{U})"), **look(7, f"{swell}*(0.7+0.6*{U})")})

if __name__ == "__main__":
    s = sheet(); o = Image.new("RGB", s.size, (34, 40, 58)); o.paste(s, (0, 0), s); o.resize((s.width * 4, s.height * 4), 0).save(sys.argv[1])
