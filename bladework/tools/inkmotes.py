"""The motes Arcania's monsters and bosses cast their skills with, in our own hand. Line Age draws every one of those skills (some seven hundred
particle files) out of the game's plain grey puffs, coloured as they are thrown. The skills keep their shapes, timing and colours; the puff is
exchanged for a sheet of eight little woodblock drawings - scrolled cloud, glint, flame, brush cut, shard, petal, spatter, ripple - in four
flat tones with an inked edge, each breaking up over its life. Every skill part has one drawing for itself and another for an accent.

    python3 tools/inkmotes.py out.png      # the sheet, over a dark ground, tinted
"""
import glob, json, math, os, re, sys, zlib
import numpy as np
from PIL import Image

C, FR, KINDS = 32, 4, 8
TONE = (70, 142, 206, 255)                                  # ink, shade, body, light: the game multiplies them by the skill's colour
Y, X = np.mgrid[0:C, 0:C]; X = (X + 0.5) / C * 2 - 1; Y = 1 - (Y + 0.5) / C * 2

def _noise(seed, n=6):
    g = np.random.default_rng(seed).random((n + 1, n + 1)); u = np.linspace(0, n - 1e-6, C); i = u.astype(int); f = u - i; f = f * f * (3 - 2 * f); a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f; b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f; return a * (1 - f[:, None]) + b * f[:, None]
def _disc(x, y, r): return r - np.hypot(X - x, Y - y)          # (above 0 inside; every shape is such a height, so that its edge can be inked)
def _turn(a): c, s = math.cos(a), math.sin(a); return X * c + Y * s, -X * s + Y * c

def shape(kind):
    """(height, light): how deep inside the shape each dot is, and how lit."""
    if kind == 0:                                                                # a scroll of cloud: a bank of lobes, one curl shaded into it
        lobes = ((-0.5, -0.22, 0.33), (0.1, -0.3, 0.4), (0.58, -0.26, 0.27), (-0.16, 0.16, 0.47), (0.36, 0.1, 0.36), (0.05, 0.5, 0.27)); h = np.max([_disc(*q) for q in lobes], 0); l = 0.5 + 0.9 * Y - 0.35 * X
        d = np.hypot(X + 0.12, Y - 0.12); a = (np.arctan2(Y - 0.12, X + 0.12) / 6.283) % 1; l = np.where((np.abs(d - 0.1 - 0.26 * a) < 0.05) & (a > 0.12), 0.1, l); return h, np.maximum(l, 0.05)
    if kind == 1:                                                                # a glint of four points, a lesser four between them
        r = np.hypot(X, Y); a = np.arctan2(Y, X); lim = 0.13 + 0.8 * np.abs(np.cos(2 * a)) ** 9 * (np.abs(np.cos(2 * a)) > 0) ; lim = np.where(np.cos(2 * a) < 0, 0.16 + 0.76 * np.abs(np.cos(2 * a)) ** 9, 0.16 + 0.76 * np.abs(np.cos(2 * a)) ** 9); lim = np.maximum(lim, 0.44 * np.abs(np.sin(2 * a)) ** 12); return (lim - r) * 0.8, 1.15 - r * 1.1
    if kind == 2:                                                                # a tongue of flame, leaning over at the tip
        t = (Y + 0.92) / 1.84; mid = 0.34 * np.sin(t * 3.4) * t - 0.08; w = 0.5 * np.sin(np.clip(t, 0, 1) ** 0.62 * math.pi) ** 0.8 * (1 - 0.35 * t); h = np.where((t > 0) & (t < 1), w - np.abs(X - mid), -1); h2 = 0.2 * np.sin(np.clip((Y + 0.7) / 1.0, 0, 1) * math.pi) - np.abs(X - mid * 0.6); return h, np.where(h2 > 0, 1.1, 0.62 - 0.35 * t)
    if kind == 3:                                                                # a cut of the brush: a crescent, dry at its tail
        r = np.hypot(X, Y + 0.5) * 1.18; a = np.arctan2(Y + 0.5, X); u = np.clip((a - 0.25) / 2.6, 0, 1); w = 0.27 * np.sin(u ** 0.7 * math.pi); h = np.where((a > 0.25) & (a < 2.85), w - np.abs(r - 1.05), -1); return np.where((u > 0.6) & (np.sin(r * 62) > 0.55), -1, h), 0.5 + (r - 1.05) * 3.2
    if kind == 4:                                                                # a shard, three faces of it to be seen
        x, y = _turn(0.32); h = np.minimum(0.4 * (1 - np.abs(y) / 0.94), 0.36) - np.abs(x); return h, np.where(x > 0.12 * (1 - np.abs(y)), 0.25, np.where(x + y * 0.18 > -0.1, 0.65, 1.1))
    if kind == 5:                                                                # a petal, its vein down the middle, a notch at the end
        x, y = _turn(-0.5); t = (y + 0.85) / 1.7; w = 0.5 * np.sin(np.clip(t, 0, 1) ** 1.35 * math.pi) ** 0.75; h = np.where((t > 0) & (t < 1), w - np.abs(x), -1); h = np.where((t > 0.86) & (np.abs(x) < (t - 0.86) * 1.4), -1, h); return h, np.where(np.abs(x + 0.05 * np.sin(t * 5)) < 0.04, -1, 0.35 + 0.75 * t - 0.5 * x)
    if kind == 6:                                                                # a spatter: one drop drawn out, four thrown off
        x, y = _turn(0.7); big = 0.36 * (1 - np.clip(-y, 0, 1) ** 1.2) - np.hypot(x, np.where(y < 0, y * 0.42, y)); h = np.max([big, *[_disc(*q) for q in ((0.44, 0.42, 0.17), (0.7, 0.7, 0.12), (0.12, 0.62, 0.11), (0.68, 0.1, 0.09))]], 0); gl = _disc(-0.1, 0.12, 0.13); return h, np.where(gl > 0, 1.3, 0.55 + 0.7 * Y - 0.35 * X)
    r = np.hypot(X, Y); a = (np.arctan2(Y, X) / 6.283) % 1                       # a ripple: two arcs, neither closed
    h = np.maximum(np.where(a < 0.72, 0.15 * np.sin(np.clip(a / 0.72, 0, 1) * math.pi) ** 0.6 - np.abs(r - 0.74), -1), np.where((a > 0.35), 0.11 * np.sin(np.clip((a - 0.35) / 0.65, 0, 1) * math.pi) ** 0.6 - np.abs(r - 0.38), -1)); return h, 0.5 + 0.6 * Y

def sheet():
    out = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        h, l = shape(k); n = _noise(k * 7 + 1) * 0.7 + _noise(k * 7 + 2, 13) * 0.3; grain = _noise(k * 7 + 3, 11)
        for f in range(FR):
            eat = (0.0, 0.05, 0.13, 0.23)[f] * (0.5 if k in (3, 7) else 1.0); q = h - eat * (0.35 + n); hole = (n < (0, 0.24, 0.38, 0.5)[f]) & ((k != 1) | ((f > 1) & (np.hypot(X, Y) > 0.2) & ((np.hypot(X, Y) * 9).astype(int) % 2 == 0))); q = np.where(k == 1, h - (0, 0.1, 0.2, 0.3)[f] * np.hypot(X, Y) * 1.5 - (0, 0.0, 0.02, 0.06)[f], q); on = (q > 0) & ~hole; p = np.pad(on, 1); inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
            t = np.digitize(l + (grain - 0.5) * 0.35 - 0.08 * f, (0.42, 0.86)) + 1; t = np.where((l < 0) & on, 0, t); t = np.where(on & ~inner & (k not in (1, 3, 7)), 0, t); a = out[k * C:(k + 1) * C, f * C:(f + 1) * C]; a[..., :3] = np.array(TONE)[t][..., None]; a[..., 3] = on * 255
    return Image.fromarray(out, "RGBA")

def write(rp):
    """Gives the sheet to a Line Age resource pack and turns every particle drawn with the game's puffs over to it. Returns how many."""
    sheet().save(os.path.join(rp, "textures", "particle", "bw_inkmotes.png")); done = 0
    for f in glob.glob(os.path.join(rp, "particles", "**", "*.json"), recursive=True):
        raw = open(f, encoding="utf-8-sig").read()
        if "textures/particle/particles" not in raw: continue
        d = json.loads(re.sub(r"(?m)^\s*//.*", "", raw)); q = d["particle_effect"]; r = q["description"]["basic_render_parameters"]; b = q["components"].get("minecraft:particle_appearance_billboard")
        if r.get("texture") != "textures/particle/particles" or not b or "uv" not in b: continue
        z = zlib.crc32(q["description"]["identifier"].encode()); main, other = z % KINDS, (z // KINDS % (KINDS - 1) + 1 + z % KINDS) % KINDS; age = "(variable.particle_age / math.max(0.01, variable.particle_lifetime))"
        r["texture"] = "textures/particle/bw_inkmotes"
        b["uv"] = {"texture_width": FR, "texture_height": KINDS, "uv": [f"math.clamp(math.floor({age} * {FR}), 0, {FR - 1})", f"math.mod(variable.particle_random_3 * 7.3, 1) < 0.7 ? {main} : {other}"], "uv_size": [1, 1]}
        b["size"] = [f"({v}) * 1.5" for v in b["size"]]                       # (a drawing wants a little more room than a puff)
        q["components"].setdefault("minecraft:particle_initial_spin", {"rotation": "variable.particle_random_2 * 360", "rotation_rate": "(variable.particle_random_1 - 0.5) * 120"})
        json.dump(d, open(f, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False); done += 1
    return done

if __name__ == "__main__":
    s = sheet(); o = Image.new("RGB", (s.height * 6, s.width * 6), (34, 38, 52)); a = np.asarray(s).astype(float); tint = [(255, 120, 60), (255, 230, 120), (255, 90, 40), (120, 200, 255), (150, 255, 210), (255, 150, 200), (190, 60, 70), (170, 130, 255)]
    for k in range(KINDS):
        for f in range(FR): c = a[k * C:(k + 1) * C, f * C:(f + 1) * C].copy(); c[..., :3] *= np.array(tint[k]) / 255; i = Image.fromarray(c.astype(np.uint8), "RGBA").resize((C * 6, C * 6), 0); o.paste(i, (k * C * 6, f * C * 6), i)
    o.save(sys.argv[1])
