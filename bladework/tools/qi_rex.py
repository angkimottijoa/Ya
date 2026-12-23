"""The sword qi of Rex's Masterworks (렉스의 명작의 검기): seven, one to each weapon. Their ideas are taken from the qi swords (tools/qi_*.py), two and two, and
made over in each weapon's own inks, in dots, with a line of ink round them, as the weapon itself is drawn (tools/rexdot.py, tools/rexmotes.py).

  rex_tide   the Sea's Trident      the flame's tongues stand as the claws of a breaking wave, on the whale's deep back
  rex_ice    the Ice Spear          the lotus' faceted blade, the mirror's splinters driven through it
  rex_star   the Staff of Judgment  the star river, its constellation strung on a blade of gold light: it is thrown, not swung
  rex_judge  the Hammer of Judgment the qilin's mane of gold and the broken plates of the earth
  rex_night  Nightmare              a rent in the world, the blood moon's thorns glowing in the middle of it
  rex_levi   Leviathan              the adder's twin fangs, a backbone in links between them
  rex_drake  Balmung                the black dragon's back, scale upon scale, and it burns

    python3 tools/qiwarp.py out.png rex_tide rex_ice ...
"""
import numpy as np
import qiart
from qiart import register
import rexmotes as RM

# name: (the qi under it, the qi over it, how strongly, the ramp dark to light, how light it is altogether)
MADE = {"rex_tide": ("whale", "flame", 1.0, RM.TIDE, 0.85), "rex_ice": ("lotus", "mirror", 0.9, RM.ICE, 0.95), "rex_star": ("radiant", "galaxy", 0.9, RM.STAR, 0.8), "rex_judge": ("qilin", "earth", 0.85, RM.GOLD, 0.85),
        "rex_night": ("void", "crimson", 1.0, RM.NIGHT, 0.9), "rex_levi": ("venom", "chain", 0.85, RM.LEVI, 0.95), "rex_drake": ("blackdragon", "flame", 0.9, RM.BLOOD, 0.95)}


def made(q):
    """The one laid on the other: both as their painters drew them, brought to one size."""
    under, over, k, _, _ = MADE[q["name"]]; W, H, S = q["W"], q["H"], qiart.SCALE; out = []
    def frames(n): s = qiart.QI[n]; return s["painter"](dict(s, v=q["v"] % s["V"], flip=False)), s
    (A, a), (B, b) = frames(under), frames(over)
    for i in range(q["N"]):
        im = np.zeros((H * S, W * S, 4))
        for fr, w in ((A, 1.0), (B, k)):
            f = fr[min(len(fr) - 1, int(i * len(fr) / q["N"]))].astype(float) / 255; h, w_ = f.shape[:2]; y = np.clip(((np.arange(H * S) + 0.5 - H * S / 2) + h / 2).astype(int), -1, h); x = ((np.arange(W * S) + 0.5) * w_ / (W * S)).astype(int)
            g = f[np.clip(y, 0, h - 1)][:, np.clip(x, 0, w_ - 1)]; al = g[..., 3] * w * ((y >= 0) & (y < h))[:, None]
            im[..., :3] = im[..., :3] * (1 - al[..., None]) + g[..., :3] * al[..., None]; im[..., 3] = al + im[..., 3] * (1 - al)
        out.append((np.clip(np.where(im[..., 3:] > 0, np.concatenate([im[..., :3] / np.maximum(im[..., 3:], 1e-3), im[..., 3:]], -1), 0), 0, 1) * 255).astype(np.uint8))
    return out


def dots(name, f, cell=2):
    """A finished picture (bent or straight) drawn over in dots of `cell` pixels: seven tones of the weapon's own ramp, hard edges, a line of ink round them."""
    m = MADE.get(name)
    if m is None: return f
    H, W = f.shape[:2]; h, w = H // cell, W // cell; g = f[:h * cell, :w * cell].astype(float) / 255; g[..., :3] *= g[..., 3:]; g = g.reshape(h, cell, w, cell, 4).mean((1, 3)); al = g[..., 3]; rgb = g[..., :3] / np.maximum(al, 1e-3)[..., None]
    lum = rgb @ [0.35, 0.45, 0.20]; hot = rgb.max(-1) * 0.55 + lum * 0.45; yy, xx = np.mgrid[0:h, 0:w]; on = al > 0.36
    if not on.any(): return np.zeros_like(f)
    lo, hi = np.percentile(hot[on], (6, 96)); t = (np.clip((hot - lo) / (hi - lo + 0.12), 0, 1.05) ** (1.25 / m[4])) * 5.9 + 0.5 + (((xx + yy) % 2) - 0.5) * 0.42
    ramp = np.asarray(m[3], float)[:7]; out = np.zeros((h, w, 4), np.uint8); out[on, :3] = ramp[np.clip(np.round(t), 0, 6).astype(int)][on]; out[on, 3] = 255
    near = np.zeros_like(on)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, d, (0, 1))
    line = near & ~on; out[line, :3] = ramp[0]; out[line, 3] = 235; r = np.zeros_like(f); r[:h * cell, :w * cell] = out.repeat(cell, 0).repeat(cell, 1); return np.ascontiguousarray(r)


NAMES = {"rex_tide": ("#cdeee6", "#146ca8", "#0a1c3c"), "rex_ice": ("#e2f6fb", "#74b4e6", "#20509e"), "rex_star": ("#fbe8a8", "#8262e0", "#1c0f4e"), "rex_judge": ("#ffeca8", "#f0ac30", "#7a4412"),
         "rex_night": ("#e03a44", "#6a4488", "#0e0716"), "rex_levi": ("#d2ee8c", "#3aa070", "#0c4038"), "rex_drake": ("#fcc860", "#e03038", "#24040a")}
for n_, (life, length, beh, H_) in {
        "rex_tide": (1.1, 4.4, {"b": "multi", "layout": [[-1.0, 0, 0.92, -15, 0], [0, 0, 1.08, 0, 1], [1.0, 0, 0.92, 15, 2]], "fin": {"b": "ground", "speed": 13, "range": 12}}, 60),
        "rex_ice": (1.1, 4.2, {"b": "echo", "ticks": 7, "fin": {"b": "fall", "count": 7, "height": 7}}, 52),
        "rex_star": (1.0, 4.4, {"b": "cast", "speed": 24, "range": 18, "count": 1, "fin": {"b": "cast", "speed": 24, "range": 20, "count": 5}}, 56),
        "rex_judge": (1.1, 4.8, {"b": "stay", "fin": {"b": "ground", "speed": 12, "range": 11}}, 60),
        "rex_night": (1.1, 4.0, {"b": "echo", "ticks": 6, "fin": {"b": "multi", "layout": [[0, 0, 1.15, 0, 0], [-0.8, 0, 0.9, -34, 2], [0.8, 0, 0.9, 34, 4], [0, 0.2, 1.0, 68, 6]]}}, 52),
        "rex_levi": (0.9, 3.4, {"b": "multi", "layout": [[-0.9, 0, 1.0, -20, 0], [0.9, 0, 1.0, 20, 1]], "fin": {"b": "boomerang", "speed": 15, "range": 8}}, 44),
        "rex_drake": (1.1, 4.6, {"b": "stay", "fin": {"b": "fly", "speed": 16, "range": 13, "pierce": 4}}, 60)}.items():
    register(n_, made, 160, H_, 12, V=1, face="along", life=life, length=length, material="alpha", beh=beh, icon=NAMES[n_], module="qi_rex")
