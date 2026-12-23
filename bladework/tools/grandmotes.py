"""What is thrown over the whole of a blow (대연출 조각): the sunburst behind it, the pillar that goes up out of it, the great ring that runs out over the
ground, and the wall of it that stands at the ring's edge. One sheet to a beast - fire, water, or wind and gold - drawn large, in the same flat tones and dark
rims as its small pieces (tools/firemotes.py), four drawings of eight frames; BP/scripts/motes.js `grand` lays them one over another.

    python3 tools/grandmotes.py out.png
"""
import json, math, os, sys
import numpy as np
from PIL import Image

C, FR, KINDS = 96, 8, 4
Y, X = np.mgrid[0:C, 0:C]; X = (X + 0.5) / C * 2 - 1; Y = 1 - (Y + 0.5) / C * 2; R, A = np.hypot(X, Y), np.arctan2(Y, X)
h_ = lambda *v: np.array([[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in v], np.uint8)
RAMPS = {"jf": h_("38080c", "8c120e", "da3010", "ff7016", "ffb834", "ffea94", "fffce6"), "jw": h_("0a1c4e", "14398c", "2264c4", "3f97e4", "86c8f2", "d2effa", "ffffff"), "jt": h_("121422", "3a4260", "8e9ab8", "ced6e8", "f2d58c", "fff0c4", "ffffff")}

def noise(seed, n, wrap=False):
    g = np.random.default_rng(seed).random((n + 1, n + 1)); u = np.linspace(0, n - 1e-6, C); i = u.astype(int); f = u - i; f = f * f * (3 - 2 * f)
    if wrap: g[-1] = g[0]
    a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f; b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f; return a * (1 - f[:, None]) + b * f[:, None]

def polar(seed, n, turns=1.0, m=5):
    """Noise laid round the middle: n lumps to the turn, m from the middle out."""
    g = np.random.default_rng(seed).random((m + 2, n)); u = (A / (2 * math.pi) * turns % 1) * n; i = u.astype(int) % n; f = u - np.floor(u); f = f * f * (3 - 2 * f); v = np.clip(R, 0, 0.999) * m; j = v.astype(int); q = v - j
    return (g[j, i] * (1 - f) + g[j, (i + 1) % n] * f) * (1 - q) + (g[j + 1, i] * (1 - f) + g[j + 1, (i + 1) % n] * f) * q

def finish(on, v, ramp):
    near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
    t = np.digitize(v, (0.1, 0.24, 0.4, 0.56, 0.74, 0.92)); im = np.zeros((C, C, 4), np.uint8); im[on, :3] = ramp[t][on]; im[on, 3] = 255; rim = near & ~on; im[rim] = (*ramp[0], 255); return im

def draw(set_, kind, f):
    ramp = RAMPS[set_]; a = f / (FR - 1); st = ("jf", "jw", "jt").index(set_); edge = np.ones((C, C), bool); edge[0] = edge[-1] = False; edge[:, 0] = edge[:, -1] = False
    if kind == 0:                                                               # the sunburst: brush strokes thrown out of the middle, long and short by turns, each splitting as it goes
        N = (22, 18, 26)[st]; rnd = np.random.default_rng(5 + st); on = np.zeros((C, C), bool); v = np.zeros((C, C)); g = 1 - (1 - a) ** 2.4; bend = (0.5, 0.95, 0.0)[st]
        for k in range(N):
            a0 = 2 * math.pi * (k + 0.35 * rnd.random()) / N; L = (0.5 + 0.48 * rnd.random() if k % 2 else 0.9 + 0.08 * rnd.random()) * (0.45 + 0.55 * g); r0 = 0.92 * a ** 1.5 * L; d = (A - a0 - bend * R * R + math.pi) % (2 * math.pi) - math.pi; u = np.clip((R - r0) / max(L - r0, 1e-3), 0, 1); w = (0.62 if k % 2 else 1.0) * 2.7 / N * np.sin(np.pi * np.clip(u * 0.86 + 0.1, 0, 1)) ** 0.8 * (1 - 0.5 * a); s = (R > r0) & (R < L) & (np.abs(d) < w); q = (1.12 - 0.85 * u) * (1 - 0.55 * np.abs(d) / np.maximum(w, 1e-3)) - 0.25 * a; on |= s; v = np.where(s & (q > v), q, v)
        if a < 0.5: c = R < 0.09 * (1 - a * 1.8) + 0.15 * polar(9, 11) * (1 - a * 1.8); on |= c; v = np.where(c, 1.2, v)
        return finish(on & edge, v, ramp)
    if kind == 1:                                                               # the pillar: streams that climb, twined; torn open from below as it dies
        n1, n2 = noise(20 + st, 7, True), noise(30 + st, 16, True); climb = np.roll(n1, -f * 9, 0); half = (0.62 + 0.16 * np.sin(Y * 5 + f * 1.1) + 0.22 * (climb - 0.5) * 2) * (0.5 + 0.5 * min(1, a * 3)) * (1 - 0.55 * a ** 2) * (1.18 - 0.36 * Y); half = half * np.where(Y > 0.55, np.clip((1.02 - Y) / 0.47, 0, 1) ** 0.6, 1); on = np.abs(X) < half
        tw = np.abs(np.sin(X * (7, 6, 9)[st] + 2.2 * np.sin(Y * 4.2 - f * 0.9) + 3 * climb)); v = 1.12 - 1.0 * np.abs(X) / np.maximum(half, 1e-3) + 0.34 * (tw - 0.5) + 0.2 * (n2 - 0.5) - 0.2 * a; gap = (tw < 0.2 + 0.42 * a) & (np.abs(X) > half * (0.35 - 0.3 * a)); on &= ~gap; on &= ~(np.roll(n2 * 0.5 + n1 * 0.5, -f * 7, 0) < 0.62 * a ** 1.7); on &= Y > -1.3 + 1.0 * a ** 2.2 + 0.4 * (n1 - 0.5)
        return finish(on & edge, np.maximum(v, 0.05), ramp)
    if kind == 2:                                                               # the ring over the ground, seen from above: a thick wreath of tongues / claws of foam / torn wind, run through with a bright line
        g = 1 - (1 - a) ** 1.9; r1 = 0.34 + 0.5 * g; N = (17, 13, 15)[st]; ph = A * N + R * (6, 13, 9)[st] + f * 0.25; saw = (ph / (2 * math.pi)) % 1; lick = (np.clip(1 - saw, 0, 1) ** 1.5 if st != 1 else np.abs(np.sin(ph / 2)) ** 0.7); n = polar(40 + st, 23); w = 0.2 * (1 - 0.62 * a); outer = r1 + 0.13 * lick * (1 - 0.4 * a); inner = r1 - w * (0.6 + 0.8 * n); on = (R < outer) & (R > inner)
        v = 0.98 - 0.8 * np.abs(R - r1) / w + 0.3 * (lick - 0.5) - 0.25 * a; v = np.where(np.abs(R - r1) < 0.022, 1.0, v); thin = inner - 0.09 - 0.05 * a; on |= (np.abs(R - thin) < 0.018) & (n > 0.35 + 0.4 * a); on &= ~(polar(50 + st, 31) < 0.7 * a ** 1.8)
        return finish(on & edge, np.maximum(v, 0.12), ramp)
    # the wall that stands round it: tongues of fire / a breaking wave with its claws / fangs of rock and wind
    g = math.sin(math.pi * min(1, 0.16 + a * 0.92)) ** 0.7; n1, n2 = noise(60 + st, 9), noise(70 + st, 18); on = np.zeros((C, C), bool); v = np.zeros((C, C)); N = (6, 4, 7)[st]; rnd = np.random.default_rng(90 + st)
    if st == 2:                                                                 # (the tiger's: fangs of rock, a lit face and a dark one, broken off as they go)
        for k in range(9):
            j = (k * 4) % 9; x0 = -0.82 + 1.64 * j / 8; ht = (0.8 + 1.0 * rnd.random()) * (1 - 0.45 * abs(x0)) * min(1, 0.3 + a * 3); w0 = 0.12 + 0.07 * rnd.random(); lean = 0.45 * x0; u = np.clip((Y + 0.96) / ht, 0, 1); cx = x0 + lean * u ** 1.4 * 0.5; w = w0 * (1 - u) ** 0.8; s = (np.abs(X - cx) < w) & (Y < -0.96 + ht); e = np.abs(np.abs(X - cx) - w) < 0.03
            q = np.where(X < cx - 0.1 * w, 0.62 - 0.3 * (1 - u), 0.3 - 0.12 * (1 - u)) + 0.3 * (u > 0.72); q = np.where(np.abs(np.sin(u * 13 + X * 5 + k)) < 0.16, 0.05, q); q = np.where(np.abs(X - cx + 0.1 * w) < 0.016, 0.68, q); q = np.where(e, 0.02, q); on |= s; v = np.where(s, q, v)
        on &= ~((n1 * 0.5 + n2 * 0.5) < 0.62 * a ** 2); return finish(on & edge, v + 0.05 * (n2 - 0.5), np.concatenate([ramp[:4], ramp[6:7], ramp[4:5], ramp[6:7]]))
    for k in range(N):
        x0 = -0.8 + 1.6 * k / (N - 1); ht = (0.95 + 0.85 * rnd.random()) * g * (1 - 0.35 * abs(x0)); lean = ((0.34, 0.62, 0.16)[st]) * (1 if st else (1 if k % 2 else -1)); u = np.clip((Y + 0.96) / max(ht, 1e-3), 0, 1); cx = x0 * 0.86 + lean * u ** 2.2 * ht * 0.6 + 0.05 * np.sin(u * 9 + f + k); w = (0.25, 0.36, 0.15)[st] * (1 - u) ** (0.75, 0.6, 0.85)[st] + 0.004; s = (np.abs(X - cx) < w) & (Y < -0.96 + ht); q = 0.35 + 0.65 * (1 - np.abs(X - cx) / w) - (0.3 if st == 0 else -0.25) * u - 0.2 * a; on |= s; v = np.where(s & (q > v), q, v)
        if st == 1:
            tip = (x0 * 0.86 + lean * ht * 0.6, -0.96 + ht)
            for j in range(4):                                                  # (its claws: the crest goes over and down in hooked fingers)
                L = (0.42 - 0.08 * j) * g
                for z in np.linspace(0, 1, 22): b = 1.5 - 2.7 * z; px, py = tip[0] - 0.05 * j + L * 0.62 * (z ** 0.8), tip[1] - 0.12 * j * g + 0.16 * g * (math.sin(b) - 1) + 0.03; c = np.hypot(X - px, Y - py) < 0.062 * g * (1 - z) ** 0.6 + 0.012; on |= c; v = np.where(c, 1.0 if z > 0.3 else 0.8, v)
    on &= ~((n1 * 0.5 + n2 * 0.5) < 0.6 * a ** 2); return finish(on & edge, np.maximum(v + 0.16 * (n2 - 0.5), 0.05), ramp)

def sheet(set_):
    o = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        for f in range(FR): o[k * C:(k + 1) * C, f * C:(f + 1) * C] = draw(set_, k, f)
    return Image.fromarray(o, "RGBA")

def write(rp):
    U = "math.clamp(variable.particle_age/variable.particle_lifetime,0,1)"; R_ = "variable.particle_random_"
    for set_ in RAMPS:
        tex = f"bw_grand_{set_}"; sheet(set_).save(os.path.join(rp, "textures", "particle", tex + ".png"))
        def out(how, comps, row, w, h, face, **k):
            pid = f"{set_}_{how}"; look = {"minecraft:particle_appearance_billboard": {"size": [w, h], "facing_camera_mode": face, "uv": {"texture_width": FR, "texture_height": KINDS, "uv": [f"math.min({FR - 1},math.floor({U}*{FR}))", row], "uv_size": [1, 1]}, **k}}
            json.dump({"format_version": "1.10.0", "particle_effect": {"description": {"identifier": f"bw:{pid}", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/" + tex}}, "components": {"minecraft:emitter_rate_instant": {"num_particles": "variable.n"}, "minecraft:emitter_lifetime_once": {"active_time": 0.05}, "minecraft:emitter_shape_point": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"}, **comps, **look}}}, open(os.path.join(rp, "particles", pid + ".particle.json"), "w"), indent=1)
        at = lambda x, y, z: {"minecraft:particle_motion_parametric": {"relative_position": [x, y, z]}}
        grow = f"variable.size*(0.55+0.45*(1-math.pow(1-{U},3)))"
        out("rays", {**at("0", "0", "0"), "minecraft:particle_initial_spin": {"rotation": "math.random(-180,180)", "rotation_rate": "math.random(-26,26)"}}, 0, grow, grow, "lookat_xyz")
        out("pillar", at("0", "variable.h*0.96", "0"), 1, "variable.size", "variable.h", "lookat_y")
        out("halo", at("0", "0.06", "0"), 2, "variable.size", "variable.size", "direction_z", direction={"mode": "custom", "custom_direction": [0, 1, 0]})
        # (n of them stand evenly in a ring that runs from r0 out to r1; the count is known, the place of each is by chance, near enough even)
        run = f"(variable.r0+(variable.r1-variable.r0)*(1-math.pow(1-{U},2.2)))"; k = f"(variable.a0+variable.arc*({R_}1-0.5))"
        out("wall", at(f"math.cos{k}*{run}", "variable.h*0.94", f"math.sin{k}*{run}"), 3, f"variable.size*(0.8+0.4*{R_}2)", "variable.h", "lookat_y")

if __name__ == "__main__":
    ims = [sheet(s) for s in RAMPS]; o = Image.new("RGB", (ims[0].width, sum(i.height for i in ims)), (60, 74, 66)); y = 0
    for i in ims: o.paste(i, (0, y), i); y += i.height
    o.resize((o.width * 2, o.height * 2), 0).save(sys.argv[1])
