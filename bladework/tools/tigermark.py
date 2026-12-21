"""The White Tiger's claw mark as one picture (bw:tiger_mark0/1): a single gash torn through the air, drawn as the tiger's
other pieces are (tools/tigerstyle.py: flat bands of steel, silver, pale and an ice-lit line, a black ink outline).
A swipe is three of them side by side, set down by the script (BP/scripts/tiger.js) so they never overlap - as one paw
makes them. No model: each mark is one particle lying along the way the claw travels (lookat_direction).

The picture runs from where the claw goes in (left: sharp, swelling quickly) to its point (right: a long, fine taper),
bowed a little (variant 0 bows up, 1 bows down). Its frames, over the particle's life:
    0-1   the tear: it is ripped in from the entry to the point, white-hot along its leading stretch
    2-6   it hangs: the white heat sinks to an ice-lit core, the halo round it fades
    7-11  it breaks from where it began: the gash splits into splinters that drop and shrink, the rest dulls to steel

    python3 tools/tigermark.py out_dir     # the frames sheet and the preview of a swipe (previews of three marks)
"""
import math, os, random, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import waterstyle
from waterstyle import Canvas
from tigerstyle import CHAR, STEEL, SILVER, PALE, ICE, WHITE, INK

W, H, N, V = 160, 28, 12, 2          # frame size (canvas units; drawn at 2x), frames, variants
REVEAL = (0.6, 1.0)                  # how far the tear has reached on frames 0 and 1
HOLD0, BREAK0 = 2, 7


def _profile(u, wmax):
    """Half-width along the gash: sharp where the claw goes in, swelling to its widest a little before the middle,
    then a long fine taper to the point - a slender crescent, never blunt."""
    p = np.clip(u, 0, 1) ** 0.78
    return wmax * np.sin(np.pi * p) ** 0.85


def mark_frames(W=W, H=H, N=N, V=V):
    rows = []
    for v in range(V):
        r_ = random.Random(3100 + 17 * v); bow = (1 if v == 0 else -1) * H * 0.16
        cuts = sorted(r_.uniform(0.06, 0.92) for _ in range(7))          # where it splits when it breaks
        drift = [r_.choice((-1, 1)) * r_.uniform(0.5, 1.2) for _ in range(len(cuts) + 1)]   # (the splinters part both ways: real gravity is the script's falling shards)
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx, cv.yy
            x0, x1 = 5.0, W - 4.0
            u = (xx - x0) / (x1 - x0)
            wmax = H * 0.2
            hw = _profile(u, wmax) * (1 + 0.12 * (waterstyle._noise(xx * 0.18, yy * 0.0 + v * 3, 11) - 0.5))
            head = REVEAL[f] if f < HOLD0 else 1.0
            if f < HOLD0: hw = hw * np.clip((head - u) / 0.14, 0, 1) ** 0.7     # (the tear's front comes to a point)
            ph = (f - BREAK0) / (N - 1 - BREAK0) if f >= BREAK0 else -1.0
            # the splinters: past the break front (from the entry on) each piece between two cuts drops, shrinks, parts
            piece = np.searchsorted(np.array(cuts), np.clip(u, 0, 1))
            dy = np.zeros_like(u); shrink = np.ones_like(u)
            if ph >= 0:
                front = ph * 1.25
                broken = u < front
                k = np.clip((front - u) / 0.45, 0, 1)                        # how long since the break passed here
                dy = np.where(broken, k * H * 0.2 * np.array(drift)[piece], 0)
                shrink = np.where(broken, np.clip(1 - k * 1.05, 0, 1), 1 - 0.15 * ph)
            cy = H / 2 + bow * (np.sin(np.pi * np.clip(u, 0, 1)) - 0.5) + dy
            d = (yy - cy) / np.maximum(hw * shrink, 1e-3)
            m = (np.abs(d) < 1) & (u >= 0) & (u <= head) & (hw * shrink > 0.35)
            if ph >= 0:
                # gaps open at the cuts as it breaks
                for c in cuts:
                    if c < ph * 1.25: m &= np.abs(u - c) > 0.012 + 0.03 * min(1, (ph * 1.25 - c) / 0.4)
            # bands across it: lit from above, an ice line along the lit edge, a white core while it is hot
            g = 0.5 - 0.5 * d
            heat = 1.0 if f < HOLD0 else max(0.0, 1 - (f - HOLD0) / (BREAK0 - HOLD0)) if f < BREAK0 else 0.0
            cool = 0 if ph < 0 else ph
            g = g - 0.35 * cool
            _fill = lambda mm, col, lv: (cv.put(mm, col), cv.level.__setitem__(mm, lv), cv.body.__ior__(mm))
            _fill(m & (g < 0.28), CHAR if cool > 0.4 else STEEL, 1)
            _fill(m & (g >= 0.28) & (g < 0.62), STEEL if cool > 0.6 else SILVER, 2)
            _fill(m & (g >= 0.62), PALE, 3)
            _fill(m & (g >= 0.82), ICE, 4)
            core = m & (np.abs(d + 0.15) < 0.22 + 0.25 * heat) & (u < head) & (heat > 0.05)
            _fill(core, WHITE, 9)
            if f < HOLD0:                                                   # the leading stretch of the tear, white-hot
                _fill(m & (u > head - 0.3), WHITE, 9)
            img = cv.finish()
            # a soft ice halo round it while it is fresh (the particle is blended, so the halo shows faintly)
            if f <= HOLD0 + 2:
                a = img[..., 3] > 0; ring = a.copy()
                for _ in range(2 * int(waterstyle.SCALE)):
                    r2 = ring.copy()
                    for sy, sx in ((1, 0), (0, 1), (-1, 0), (0, -1)): r2 |= np.roll(ring, (sy, sx), (0, 1))
                    ring = r2
                ring &= ~a
                fade = 1 - max(0, f - HOLD0 + 1) / 4
                img[ring, :3] = ICE; img[ring, 3] = int(110 * fade)
            out.append(img)
        rows.append(np.concatenate(out, axis=1))
    return np.concatenate(rows, axis=0)


def write(folder):
    """bw_el_t_mark<v>.png, one texture per variant (12 frames side by side), drawn at 2x."""
    waterstyle.SCALE = 2
    try:
        a = mark_frames()
        h2 = H * 2
        for v in range(V): waterstyle.save(a[v * h2:(v + 1) * h2], os.path.join(folder, f"bw_el_t_mark{v}.png"))
    finally:
        waterstyle.SCALE = 1


LIFE = 0.9                            # (s: the particle's life; the frames are stretched over it)


def write_data(bp):
    """BP/scripts/tiger_data.js: the swipe's layout and timings for tiger.js, and how many variants each piece has."""
    import json, tigerstyle
    with open(os.path.join(bp, "scripts", "tiger_data.js"), "w") as f_:
        f_.write("// Generated by tools/tigermark.py - the White Tiger's claw marks (one picture, bw:tiger_mark0/1, three to a swipe)\n")
        f_.write("export const MARK = " + json.dumps({"layout": LAYOUT, "gap": GAP, "aspect": round(ASPECT, 4), "life": LIFE,
                                                       "tear": round(len(REVEAL) / N * LIFE, 3), "breakAt": round(BREAK0 / N * LIFE, 3), "variants": V}) + ";\n")
        f_.write("export const PIECES = " + json.dumps({n: v[4] for n, v in tigerstyle.TIGER.items()}) + ";\n")


# ---------------------------------------------------------------- the layout of a swipe (shared with tiger.js)
# Three marks side by side, as one paw makes them: the middle claw longest and a little ahead, the outer two a touch
# shorter, set back, fanned out a few degrees, apart by GAP (of the mark's length) so they never touch.
LAYOUT = [  # (across, along, length, fan degrees, delay ticks)
    (-1, -0.07, 0.88, -3.5, 1), (0, 0.06, 1.0, 0.0, 0), (1, -0.03, 0.92, 3.5, 0)]
GAP = 0.15                            # (of a mark's length, between claws)
ASPECT = H / W                        # (the particle's height over its length)


def preview(out_dir, ang=-50, flip=False):
    """What a swipe looks like, face on (as the player sees it), at each frame: three marks laid out as tiger.js does."""
    from PIL import Image
    waterstyle.SCALE = 2
    sheet = mark_frames(); waterstyle.SCALE = 1
    fw, fh = W * 2, H * 2
    tex = [[sheet[v * fh:(v + 1) * fh, f * fw:(f + 1) * fw] for f in range(N)] for v in range(V)]
    S = 360; L = 300.0                # scene px, one mark's length in px
    a = math.radians(ang); d = (math.cos(a), -math.sin(a)); n = (-d[1], d[0])      # (screen y down)
    v = 1 if flip else 0
    frames = []
    for t in range(N + 2):
        bg = Image.new("RGBA", (S, S), (88, 118, 148, 255))
        g = np.array(bg).astype(float); g[int(S * 0.68):, :, :3] = (72, 104, 60); bg = Image.fromarray(g.astype(np.uint8))
        for (i, along, ln, fan, dl) in LAYOUT:
            k = t - dl
            if k < 0 or k >= N: continue
            img = Image.fromarray(tex[v][k].astype(np.uint8), "RGBA")
            w_, h_ = int(L * ln), max(2, int(L * ln * ASPECT))
            img = img.resize((w_, h_), Image.NEAREST).rotate(ang + fan, expand=True, resample=Image.NEAREST)
            cx = S / 2 + d[0] * along * L + n[0] * i * GAP * L
            cy = S / 2 + d[1] * along * L + n[1] * i * GAP * L
            bg.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))
        frames.append(bg)
    strip = Image.new("RGBA", (S * 7, S * 2))
    for q, fr in enumerate(frames[:14]): strip.paste(fr, ((q % 7) * S, (q // 7) * S))
    strip.save(os.path.join(out_dir, f"mark_swipe_{ang}{'_f' if flip else ''}.png"))
    frames[0].save(os.path.join(out_dir, f"mark_swipe_{ang}{'_f' if flip else ''}.gif"), save_all=True, append_images=frames[1:], duration=75, loop=0)
    return strip


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    from PIL import Image
    waterstyle.SCALE = 2; a = mark_frames(); waterstyle.SCALE = 1
    bg = Image.new("RGBA", (a.shape[1], a.shape[0]), (70, 80, 90, 255)); bg.alpha_composite(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"))
    bg.save(os.path.join(out, "mark_frames.png"))
    for ang in (-50, -130, -90, 184): preview(out, ang)
