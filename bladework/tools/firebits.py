"""The Vermilion Bird's embers: the pieces of fire its cut leaves behind, each its own shape, in the cut's own fire bands
(elemfx.FIRE) with the same dark line round them. The script (elements.js: emberDebris) puts each kind where and when
the cut would throw it off. Each painter returns rows of variants, frames side by side."""
import math, random
import numpy as np


def _E():
    import elemfx
    return elemfx


def _img(field, dim=0.0):
    """Fire field -> picture, cooled by `dim` (0..1): the bands slide down towards the deep red as it dies."""
    E = _E(); f = np.where(field > 0, np.maximum(field - dim * 0.55, 0.105), 0)
    return E.outline(E.bands(f, E.FIRE), (62, 8, 6))


def _rows(rows):
    return np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)


def _tongue(shape, *a, **k):
    return _E().fire_tongue(*a, shape=shape, **k)


def spark_frames(W=24, H=8, N=5, V=3):
    """bw:vermilion_spark: a spark shooting off - a white-hot head with a cross of light, a streak behind it, the streak
    shortening and the head cooling. Flies head first (to the right)."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            ph = f / (N - 1); yy, xx = np.mgrid[0:H, 0:W].astype(float); hx, hy = W - 4 - v, H / 2
            L = (W - 8) * (1 - 0.55 * ph) * (0.7 + 0.15 * v)
            streak = (xx < hx) & (xx > hx - L) & (np.abs(yy - hy) < 0.6 + 0.9 * (xx - hx + L) / L)
            field = np.where(streak, 0.25 + 0.55 * (xx - hx + L) / L, 0)
            head = np.hypot((xx - hx) / (2.2 - 0.5 * ph), (yy - hy) / (1.4 - 0.3 * ph)) < 1     # (an elongated white-hot teardrop head)
            field = np.where(head, 0.95, field)
            out.append(_img(field, 0.5 * ph))
        rows.append(out)
    return _rows(rows)


def ember_frames(W=16, H=16, N=6, V=3):
    """bw:vermilion_ember: a fleck of flame, a little comma tumbling as it flies, burning down from yellow to red."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            ph = f / (N - 1); ang = 0.6 * v + 1.1 * f
            L = (4, 8, 12)[v] * (1 - 0.25 * ph); x0, y0 = W / 2 + L * 0.4 * math.cos(ang), H / 2 + L * 0.4 * math.sin(ang)
            if v == 0: fl = _tongue((H, W), x0, y0, ang + math.pi, L + 2, 2.2 - 0.5 * ph, bend=0.6, hot=0.35)                          # a comma
            elif v == 1:                                                                # an S: two curves, the second bending back
                fl = np.maximum(_tongue((H, W), x0, y0, ang + math.pi, L * 0.6, 2.3 - 0.5 * ph, bend=0.7, hot=0.35),
                                _tongue((H, W), x0 - L * 0.55 * math.cos(ang) + 1.5 * math.sin(ang), y0 - L * 0.55 * math.sin(ang) - 1.5 * math.cos(ang), ang + math.pi + 0.5, L * 0.55, 1.4, bend=-0.8, hot=0.1))
            else:                                                                       # split: one head, two tips
                fl = np.maximum(_tongue((H, W), x0, y0, ang + math.pi + 0.25, L * 0.95, 2.2 - 0.5 * ph, bend=0.3, hot=0.35), _tongue((H, W), x0, y0, ang + math.pi - 0.3, L * 0.45, 1.5, bend=-0.2, hot=0.25))
            out.append(_img(fl, 0.7 * ph))
        rows.append(out)
    return _rows(rows)


def cinder_frames(W=24, H=24, N=6, V=2):
    """bw:vermilion_cinder: a scatter of glowing cinders drifting apart, winking out one by one."""
    rows = []
    for v in range(V):
        r_ = random.Random(2100 + v); pts = [(r_.uniform(0, math.tau), r_.uniform(0.15, 1.0), r_.uniform(0.8, 1.6), r_.random()) for _ in range(9)]
        out = []
        for f in range(N):
            ph = f / (N - 1); yy, xx = np.mgrid[0:H, 0:W].astype(float); field = np.zeros((H, W))
            for a, d, s, q in pts:
                if q < ph * 0.8: continue
                x, y = W / 2 + math.cos(a) * d * (4 + 6 * ph), H / 2 + math.sin(a) * d * (4 + 6 * ph) - 3 * ph
                field = np.maximum(field, np.where(np.hypot((xx - x) / (0.75 + 0.6 * q), (yy - y) / (1.3 - 0.5 * q)) < (s + 0.35) * (1 - 0.3 * ph), 0.5 + 0.4 * q, 0))
            out.append(_img(field, 0.6 * ph))
        rows.append(out)
    return _rows(rows)


def afterflame_frames(W=24, H=32, N=8, V=3):
    """bw:vermilion_afterflame: fire left burning where the cut passed - a little flame of two or three tongues that
    flickers up, then sinks to a bed of embers."""
    rows = []
    for v in range(V):
        r_ = random.Random(2200 + v); tg = [(0, 1.0, 3.6, r_.uniform(0, 6))] + [(r_.choice((-3.5, 3.5)), r_.uniform(0.45, 0.7), r_.uniform(2.0, 2.8), r_.uniform(0, 6)) for _ in range(1 + v % 2)]
        out = []
        for f in range(N):
            ph = f / (N - 1); life = min(1.0, (f + 1) / 2.5) * (1 - 0.8 * max(0, ph - 0.35) / 0.65); field = np.zeros((H, W))
            for ox, L, wd, q in tg:
                ang = -math.pi / 2 + 0.12 * math.sin(f * 1.4 + q) - 0.03 * ox
                field = np.maximum(field, _tongue((H, W), W / 2 + ox * 0.6, H - 4, ang, (H - 6) * L * life + 1, wd * (0.6 + 0.4 * life), bend=0.5 * math.sin(f + q), hot=0.2))
            yy, xx = np.mgrid[0:H, 0:W].astype(float); bed = (np.abs(xx - W / 2) < 6 - 2 * (1 - ph)) & (np.abs(yy - H + 3.5) < 1.2)
            field = np.where(bed & (field == 0), 0.3 + 0.2 * (np.sin(xx * 2.1 + f) > 0), field)
            out.append(_img(field, 0.4 * max(0, ph - 0.4)))
        rows.append(out)
    return _rows(rows)


def flare_frames(W=32, H=32, N=6, V=2):
    """bw:vermilion_flare: fire flaring up - a hot round burst that throws out tongues all round and breaks into them."""
    rows = []
    for v in range(V):
        r_ = random.Random(2300 + v); tg = [(r_.uniform(0, math.tau), r_.uniform(0.6, 1.0), r_.choice((-0.6, 0.6))) for _ in range(6 + v)]
        out = []
        for f in range(N):
            ph = f / (N - 1); yy, xx = np.mgrid[0:H, 0:W].astype(float); field = np.zeros((H, W))
            core = 3.0 * (1 - ph) ** 1.3
            if core > 0.8: field = np.where(np.hypot(xx - W / 2, yy - H / 2) < core * (1 + 0.25 * np.sin(np.arctan2(yy - H / 2, xx - W / 2) * 5 + v)), 0.62 - 0.3 * ph, 0)
            for a, L, b in tg:
                rr = 2 + 7 * ph; x, y = W / 2 + math.cos(a) * rr, H / 2 + math.sin(a) * rr
                field = np.maximum(field, _tongue((H, W), x, y, a, 8 * L * (0.95 + 0.4 * ph), 3.0 * (1 - 0.5 * ph), bend=b, hot=0.25 - 0.2 * ph))
            out.append(_img(field, 0.45 * ph))
        rows.append(out)
    return _rows(rows)


def curl_frames(W=48, H=24, N=6, V=3):
    """bw:vermilion_curl: a tongue of flame torn off the cut, flying head first (to the right) and curling as it goes,
    thinning to a wisp."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            ph = f / (N - 1); b = (0.5 + 0.4 * ph) * (1 if v != 1 else -1); L = (W - 12) * (1 - 0.3 * ph)
            if v < 2: fl = _tongue((H, W), W - 8, H / 2, math.pi, L, 5.5 * (1 - 0.45 * ph) - v * 0.6, bend=b * 0.45, hot=0.3)
            else:                                                                       # an S-bent ribbon with a forked tail
                fl = np.maximum(_tongue((H, W), W - 8, H / 2 + 2, math.pi, L * 0.55, 5 * (1 - 0.4 * ph), bend=0.5, hot=0.3),
                                _tongue((H, W), W - 8 - L * 0.5, H / 2 + 2 - L * 0.14, math.pi, L * 0.5, 2.6 * (1 - 0.3 * ph), bend=-0.6, hot=0.1))
                fl = np.maximum(fl, _tongue((H, W), W - 8 - L * 0.55, H / 2 - L * 0.12, math.pi - 0.5, L * 0.3, 1.6, bend=0.2, hot=0.0))
            out.append(_img(fl, 0.6 * ph))
        rows.append(out)
    return _rows(rows)


def smoke_frames(W=32, H=32, N=6, V=2):
    """bw:vermilion_smoke: a wisp of dark smoke rising off the burnt ground, curling and thinning."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            ph = f / (N - 1); yy, xx = np.mgrid[0:H, 0:W].astype(float); E = _E()
            cx = W / 2 + 4 * np.sin(yy * 0.25 + f * 0.8 + v * 2) * (1 - yy / H)
            w = (2.5 + 4 * ph) * (0.4 + 0.6 * (1 - np.abs(yy - H / 2) / (H / 2)))
            m = (np.abs(xx - cx) < w) & (yy > 3 + 6 * (1 - ph)) & (yy < H - 3) & (E.noise(xx * 0.3, yy * 0.25 - f, 2400 + v) > 0.25 + 0.4 * ph)
            img = np.zeros((H, W, 4)); img[m] = (107, 90, 85, 255); img[m & (xx < cx - w * 0.3)] = (84, 70, 66, 255); img[m & ~np.roll(m, 1, 0)] = (140, 122, 116, 255)
            out.append(E.outline(img, (30, 20, 20)))
        rows.append(out)
    return _rows(rows)


EMBERS = {  # name: (painter, frame w, h, frames, variants, facing)
    "spark": (spark_frames, 24, 8, 5, 3, "lookat_direction"), "ember": (ember_frames, 16, 16, 6, 3, "lookat_xyz"),
    "cinder": (cinder_frames, 24, 24, 6, 2, "lookat_xyz"), "afterflame": (afterflame_frames, 24, 32, 8, 3, "lookat_y"),
    "flare": (flare_frames, 32, 32, 6, 2, "lookat_xyz"), "curl": (curl_frames, 48, 24, 6, 3, "lookat_direction"),
    "smoke": (smoke_frames, 32, 32, 6, 2, "lookat_xyz")}
