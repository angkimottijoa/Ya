"""The Vermilion Bird's art (염익난무, the Dance of Burning Wings; BP/scripts/jujak.js), in the round: bw:fire_wings, the wielder's own wings for as long as it lasts. One pair, worn all the while; every blow of the wielder is a beat of them.
What they do is not told by their age, as with the other things here, but by what is asked of them: `bw:beat` (0 held open, 1 the left strikes, 2 the right, 3 both come down from over the head, 4 both shut on what is ahead, 5 wrapped about the wielder, who goes
through the foes; 6 thrown open again and gone), `bw:heat` (0 red, 1 gold, 2 white), `bw:burn` (0..1, how far it has gone to ash).

Space: blocks, x to the wielder's right, y up, z ahead; the origin is at the wielder's feet.
    python3 tools/firewing3d.py RP BP"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
import skysea3d as K, oneblow3d as B
from beastmove import angles
from qiart import fbm, noise
V = lambda *a: np.array(a, float); about = B.about; TAU = 2 * math.pi; ZZ = np.diag([1.0, 1, -1]); STEP = 1 / 30; SKIN = lambda R: angles(ZZ @ R @ ZZ); X_, Y_, Z_ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
INK, PLUM, WINE, CRIMSON, RED, FIRE, AMBER, GOLD, CREAM, WHITE = (38, 14, 28), (62, 16, 34), (100, 22, 34), (150, 28, 32), (206, 50, 34), (234, 92, 38), (244, 142, 50), (250, 194, 92), (254, 230, 168), (255, 250, 232)
RAMP = [PLUM, WINE, CRIMSON, RED, FIRE, AMBER, GOLD, CREAM, WHITE]
# ---------------------------------------------------------------- the picture: the feathers, and the fire that comes off them; for each heat (h) and each flicker (ph)
TW, TH = 512, 256; PLACE = {}; FLICK, ASH = 3, 4
def feather(w, h, seed, lo, hi, flame, ph):
    """One feather, root at the top: dark at the root, and hotter down it (`lo`..`hi` of the ramp); barbs swept back from the quill; the end of it is no longer feather, but fire."""
    y, x = np.mgrid[0:h, 0:w].astype(float); u = (y + .5) / h; m = (w - 1) / 2; s = (x - m) / (w / 2); s = s - .12 * np.sin(u * 5 + seed) * u; e = np.clip(u * 5, .4, 1) * np.clip((1.03 - u) * 2.6, 0, 1) ** .62; q = np.abs(s) / np.maximum(e, .01)
    barb = np.modf(u * h / 5.0 - np.abs(s) * 1.5 + 30)[0]; k = lo + (hi - lo) * u ** 1.15 + .9 * (fbm(np.abs(s) * 2 + seed, u * 9, seed, 2) - .5) - .8 * (barb < .22) - .9 * q ** 3; k = np.where(np.abs(s) < 1.2 / w, k + 1.6, k)
    f = np.clip((u - (1 - flame)) / flame, 0, 1); k = k + 1.1 * f * (1 - q); a = np.zeros((h, w, 4), np.uint8); a[..., :3] = np.array(RAMP)[np.clip(np.round(k), 0, 8).astype(int)]
    lick = noise(x * .42 + seed * 3, y * .10 - ph * 2.2, seed + 3) * .75 + .25 * noise(x * .9, y * .3 - ph * 4, seed); a[..., 3] = np.where((q < 1) & ~((f > 0) & (lick < f * .85 - .10)), 255, 0); return a
def tongue(w, h, seed, lo, hi, ph):
    """A tongue of fire, root at the top: it narrows, leans, and splits."""
    y, x = np.mgrid[0:h, 0:w].astype(float); u = (y + .5) / h; a = np.zeros((h, w, 4), np.uint8); best = np.zeros((h, w))
    for c0, W, L, sw in ((.5, .95, 1.0, .16), (.26, .55, .72, .22), (.76, .5, .62, .20)):
        c = c0 + sw * np.sin(u * 5.2 - ph * TAU + seed + c0 * 7) * u; t = np.clip(u / L, 0, 1); half = W / 2 * np.clip(u * 3.2, .08, 1) ** .8 * (1 - t) ** .8 * (.8 + .3 * np.sin(u * 9 - ph * TAU + seed)); best = np.maximum(best, np.where(u < L, 1 - np.abs((x + .5) / w - c) / np.maximum(half, .001), 0) * (1.05 - .35 * t))
    k = lo + (hi - lo) * best ** .8; a[..., :3] = np.array(RAMP)[np.clip(np.round(k), 0, 8).astype(int)]; a[..., 3] = np.where(best > .06, 255, 0); return a
def picture(heat=0, ph=0.0):
    o = np.zeros((TH, TW, 4), np.uint8); H = 1.25 * heat
    def put(n, a, x, y): h, w = a.shape[:2]; o[y:y + h, x:x + w] = a; PLACE[n] = (x, y, x + w, y + h)
    for j in range(5): put(("great", j), feather(22, 104, j, 1.2 + H * .8 + .3 * (j % 2), 5.0 + H * .95, .42, ph), 24 * j, 0)
    for j in range(5): put(("mid", j), feather(16, 48, 10 + j, 1.8 + H * .8 + .35 * (j % 2), 5.2 + H, .22, ph), 124 + 18 * j, 0)
    for j in range(5): put(("small", j), feather(12, 26, 20 + j, 2.0 + H * .8 + .4 * (j % 3), 4.9 + H, .12, ph), 124 + 14 * j, 52)
    for j in range(4): put(("fire", j), tongue(28, 80, 30 + j, 2.2 + H * .7, 6.4 + H * .9, ph + j * .27), 220 + 30 * j, 0)
    y, x = np.mgrid[0:20, 0:40]
    for j in range(2): k = 2.4 + H + j + 1.6 * fbm(x * .16 + j * 9, y * .3 - ph * 2, 4 + j, 2); t = np.zeros((20, 40, 4), np.uint8); t[..., 3] = 255; t[..., :3] = np.array(RAMP)[np.clip(np.round(k), 0, 8).astype(int)]; put(("flesh", j), t, 42 * j, 110)
    return o
def ash(tex, n):
    """Going: the picture is eaten away from the thin of it, the edge of what is left glowing; then black flakes, and nothing."""
    y, x = np.mgrid[0:TH, 0:TW].astype(float); g = .6 * fbm(x * .11, y * .11, 3, 3) + .4 * noise(x * .5, y * .5, 8); g = (g - g.min()) / (g.max() - g.min()); out = []
    for i in range(n): t = .24 + .50 * i / (n - 1); o = tex.copy(); gone = g < t; edge = g < t + .05; char = g < t + .13; o[char, :3] = np.where(o[char, :3].sum(1, keepdims=True) > 300, CRIMSON, PLUM); o[edge, :3] = GOLD; o[gone, 3] = 0; out.append(o)
    return out
def skins(): L = [picture(h, k / FLICK) for h in range(3) for k in range(FLICK)]; return L + ash(L[6], ASH)

# ---------------------------------------------------------------- the wings
ARM = [V(0, 0, 0), V(2.6, 1.5, 0), V(5.6, 2.3, 0), V(7.2, 2.0, 0)]
def plume(M, b, o, y, n, L, w, uv, droop=.10):
    """A feather of two lengths, the outer bent back a little, and ridged along the quill (two halves): it has a body from every side."""
    y = B.unit(y); n = B.unit(n - y * (n @ y)); x = np.cross(y, n); u0, v0, u1, v1 = uv; um = (u0 + u1) / 2
    for i, (t0, t1) in enumerate(((0, .5), (.5, 1))):
        c0, c1 = (o + y * L * t - n * droop * L * t * t for t in (t0, t1)); va, vb = v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1
        for sx, ua, ub in ((-1, u0, um), (1, um, u1)): e = x * sx * w / 2 - n * .13 * w; q = [c0, c0 + e, c1 + e, c1] if sx > 0 else [c0 + e, c0, c1, c1 + e]; M.plate(b, q, (ua, va, ub, vb), thick=.035, lap=1.0)
def wing(M, n, root, sg, parent):
    """One wing, open, in the plane x-y with its face ahead: bones n+a (arm), n+f (forearm), n+h (hand), and a bone to each great feather. -> feathers: bone -> (how far in, its angle)."""
    J = [root + p * [sg, 1, 1] for p in ARM]; a, f, h = M.bone(n + "a", parent, tuple(J[0])), M.bone(n + "f", n + "a", tuple(J[1])), M.bone(n + "h", n + "f", tuple(J[2])); face = V(0, 0, 1); r = random.Random(4); g = {}; D = lambda deg, z=0.0: V(sg * math.cos(math.radians(deg)), math.sin(math.radians(deg)), z)
    on = lambda s: J[min(2, int(s))] + (J[min(2, int(s)) + 1] - J[min(2, int(s))]) * (s - min(2, int(s)))
    for i in range(9):                                                   # the hand: nine great feathers, spread like fingers, and fire between them
        u = i / 8; o = on(3 - .95 * u); an = 24 - 104 * u ** .92; b = M.bone(f"{n}p{i}", h, tuple(o)); L = 5.6 - 1.7 * abs(u - .3) - .5 * u + r.uniform(-.2, .2); plume(M, b, o - V(0, 0, .05 * i), D(an, -.06), face, L, 1.15, PLACE["great", i % 5]); g[f"{n}p{i}"] = (u, an)
        if i % 2 == 0: plume(M, b, o + D(an) * L * .55 - V(0, 0, .22), D(an - 7, -.14), face, L * .85, 1.5, PLACE["fire", (i // 2) % 4], .2)
    for i in range(9):                                                   # the forearm's and the arm's: shorter and shorter to the shoulder, that the wielder is not hidden
        u = i / 8; s = 1.98 - 1.36 * u; o = on(s); an = -84 - 16 * u; L = 4.0 - 3.2 * u ** .85 + r.uniform(-.15, .15); b = f if s >= 1 else a; plume(M, b, o - V(0, 0, .06 * (i % 3)), D(an, -.05), face, L, 1.05 - .3 * u, PLACE["great", (i * 2 + 1) % 5])
        if i % 2 == 0 and i < 7: plume(M, b, o + D(an) * L * .5 - V(0, 0, .2), D(an + 8, -.16), face, L * .8, 1.2 - .3 * u, PLACE["fire", (i // 2 + 1) % 4], .2)
    for row, (L, w, z, cnt, kind) in enumerate(((2.5, .80, .10, 17, "mid"), (1.55, .62, .19, 19, "small"), (.95, .52, .27, 20, "small"))):      # over the roots of them three ranks, each finer than the last
        for i in range(cnt):
            s = 3 * (i + .3 * (row % 2)) / cnt; o = on(s); k = min(2, int(s)); an = -100 + 70 * (s / 3) ** 1.7 + r.uniform(-4, 4); l = L * (.16 + .84 * min(1, s / 1.5)) * r.uniform(.9, 1.1); plume(M, (a, f, h)[k], o + V(0, .10, z), D(an, -.03), face, l, w, PLACE[kind, (i * 2 + row) % 5], .05)
    for k, b in enumerate((a, f, h)):                                    # and the limb: three runs of it, round, thinner to the end
        d = J[k + 1] - J[k]
        for q in range(3): t = (.34, .28, .20)[k] * (1 - .08 * q); x0, y0, x1, y1 = PLACE["flesh", (k + q) % 2]; M.plate(b, [J[k] + d * q / 3 + V(0, .06 + t / 2, .1), J[k] + d * (q + 1.05) / 3 + V(0, .06 + t / 2, .1), J[k] + d * (q + 1.05) / 3 + V(0, .06 - t / 2, .1), J[k] + d * q / 3 + V(0, .06 - t / 2, .1)], (x0, y0, x1, y1), thick=t, lap=1.0)
    return g
ROOT = V(0, 1.42, -.22)
def body():
    M = K.Mesh(); picture(); M.bone("back", None, tuple(ROOT)); return M, {n: wing(M, n, ROOT + V(sg * .14, 0, 0), sg, "back") for sg, n in ((1, "R"), (-1, "L"))}

# ---------------------------------------------------------------- what they do: keys (s) of each wing: how far folded (0..1), raised (deg), swept forward (deg), turned about its own length (deg); and of the back: turned, bent forward, rolled
def eased(T, keys):
    a, b = np.array([k[0] for k in keys], float), np.array([k[1:] for k in keys], float); o = np.zeros((len(T), b.shape[1])); i = np.clip(np.searchsorted(a, T, side="right") - 1, 0, len(a) - 2); u = np.clip((T - a[i]) / (a[i + 1] - a[i]), 0, 1); s = u * u * (3 - 2 * u); return b[i] + (b[i + 1] - b[i]) * s[:, None]
REST = (.05, 38, 22, 0); SHUT = (1.0, 40, -20, 0)      # (held high, and a little ahead: the wielder, and who looks over their shoulder, sees between them)
STRIKE = [(0, *REST), (.07, .16, 74, -6, -10), (.13, .06, 66, 2, -8), (.20, -.06, 14, 62, 6), (.27, -.02, -10, 112, 10), (.36, .22, -4, 104, 4), (.60, *REST)]      # (drawn up and back; thrown over and across, and past)
HOLD = [(0, *REST), (.10, .16, 54, 10, 0), (.24, .12, 60, 4, 0), (.60, *REST)]                                                                                    # (the other one gives way to it)
MOVES = {      # name: (loop, right, left, back)
    "open": (False, [(0, *SHUT), (.08, *SHUT), (.26, -.12, 34, 6, 0), (.34, -.08, 38, 12, 0), (.5, *REST)], None, [(0, 0, 0, 0), (.5, 0, 0, 0)]),
    "rest": (True, [(0, *REST), (.8, .0, 43, 16, 0), (1.5, .09, 34, 28, 0), (2.0, *REST)], None, [(0, 0, 0, 0), (2, 0, 0, 0)]),
    "left": (False, HOLD, STRIKE, [(0, 0, 0, 0), (.09, -26, -4, 0), (.24, 34, 10, 0), (.36, 30, 8, 0), (.6, 0, 0, 0)]),
    "right": (False, STRIKE, HOLD, [(0, 0, 0, 0), (.09, 26, -4, 0), (.24, -34, 10, 0), (.36, -30, 8, 0), (.6, 0, 0, 0)]),
    "down": (False, [(0, *REST), (.12, .20, 78, -10, 0), (.18, .04, 74, -14, 0), (.27, -.08, 62, 10, 0), (.40, .02, 56, 8, 0), (.68, *REST)], None, [(0, 0, 0, 0), (.13, 0, -24, 0), (.18, 0, -18, 0), (.265, 0, 92, 0), (.30, 0, 86, 0), (.40, 0, 88, 0), (.68, 0, 0, 0)]),
    "both": (False, [(0, *REST), (.12, .10, 40, -14, -8), (.18, .02, 30, 2, -8), (.28, -.06, 6, 84, 6), (.34, .0, 2, 92, 8), (.44, .10, 4, 86, 4), (.72, *REST)], None, [(0, 0, 0, 0), (.14, 0, -14, 0), (.28, 0, 14, 0), (.44, 0, 10, 0), (.72, 0, 0, 0)]),
    "dive": (False, [(0, *REST), (.14, .02, 66, 0, 0), (.32, .10, -30, -6, 0), (.42, .16, -46, -10, 0), (1.2, .16, -46, -10, 0)], None, [(0, 0, 0, 0), (.14, 0, -16, 0), (.32, 0, 70, 0), (.42, 0, 80, 10), (.62, 0, 82, -10), (.82, 0, 80, 8), (1.2, 0, 82, 0)]),
    "burst": (False, [(0, .16, -46, -10, 0), (.16, -.14, 42, 4, 0), (.30, -.08, 50, 14, 0), (.8, .04, 44, 22, 0)], None, [(0, 0, 60, 0), (.16, 0, -10, 0), (.8, 0, 0, 0)])}
def move(name, G, step=STEP):
    loop, kR, kL, kB = MOVES[name]; end = kR[-1][0]; T = np.arange(0, end + 1e-6, step); A = {}; mir = lambda k: k
    look = (lambda t: np.mod(t, end)) if loop else (lambda t: np.clip(t, 0, end))
    for n, sg, keys in (("R", 1, kR), ("L", -1, kL or kR)):
        q = lambda d: eased(look(T - d), keys)
        f0, up, fw, tw = q(0).T; f1, _, w1, _ = q(.025).T; f2, _, w2, _ = q(.05).T
        A[n + "a"] = {"rotation": np.array([SKIN(about(Y_, -sg * w) @ about(Z_, sg * (u + 26 * f)) @ about(X_, t)) for f, u, w, t in zip(f0, up, fw, tw)])}
        A[n + "f"] = {"rotation": np.array([SKIN(about(Z_, -sg * 122 * f) @ about(Y_, -sg * d)) for f, d in zip(f1, np.clip((w1 - fw) * .55, -40, 40))])}
        A[n + "h"] = {"rotation": np.array([SKIN(about(Z_, sg * 70 * f) @ about(Y_, -sg * d)) for f, d in zip(f2, np.clip((w2 - w1) * .8, -45, 45))])}
        for b, (u, an) in G[n].items(): w3 = q(.06 + .035 * (1 - u))[:, 2]; A[b] = {"rotation": np.array([SKIN(about(Z_, sg * (-62 - an) * .85 * np.clip(f, -.12, 1)) @ about(Y_, -sg * d)) for f, d in zip(f2, np.clip((w3 - w2) * .55, -30, 30))])}
    A["back"] = {"rotation": np.array([SKIN(about(Y_, y) @ about(X_, p) @ about(Y_ if name == "dive" else Z_, r)) for y, p, r in eased(T, kB)])}
    return T, A

# ---------------------------------------------------------------- into the packs
BEATS = ["open", "left", "right", "down", "both", "dive", "burst"]      # (bw:beat, as the script asks for them; "rest" comes of itself after)
def write(rp, bp):
    M, G = body(); M.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **M.B}; M.B["back"]["parent"] = "facing"; N = "fire_wings"; tex = skins(); K.TW, K.TH = TW, TH
    live = "math.floor(math.mod(query.life_time * 11, 3))"; skin = f"query.property('bw:burn') > 0.01 ? {3 * FLICK} + math.min({ASH - 1}, math.floor(query.property('bw:burn') * {ASH})) : query.property('bw:heat') * {FLICK} + {live}"
    B.store(rp, bp, N, tex, M.geo(N, (40, 30)), {"facing": {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}}, 1, 30, skin, ("Wings of Fire", "불의 날개"))
    tight = dict(separators=(",", ":")); J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); save = lambda o, *p, **k: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, **k)
    a = J(rp, "animations", f"bw_{N}.animation.json"); keys = 0; rate = "query.anim_time + query.delta_time * (1 + 0.3 * query.property('bw:heat'))"
    for name in MOVES:
        T, A = move(name, G); b = B.tracks(T, A); keys += sum(len(v) for x in b.values() for v in x.values() if isinstance(v, dict)); a["animations"][f"animation.bw.{N}.{name}"] = {"animation_length": round(float(T[-1]), 3), "loop": True if MOVES[name][0] else "hold_on_last_frame", "bones": b, **({"anim_time_update": rate} if name in BEATS[1:5] else {})}
    save(a, rp, "animations", f"bw_{N}.animation.json", **tight)
    # one move into the next, blended: whatever is asked for is begun at once, from wherever they are
    st = {}; ask = lambda i: f"query.property('bw:beat') == {i}"; go = lambda me: [{n: ask(i)} for i, n in enumerate(BEATS) if n != me]
    for i, n in enumerate(BEATS): st[n] = {"animations": [n], "transitions": go(n) + ([{n + "_rest": "query.all_animations_finished"}] if i < 5 else []), "blend_transition": .06}; i < 5 and st.__setitem__(n + "_rest", {"animations": ["rest"], "transitions": go(n), "blend_transition": .10})
    c = f"controller.animation.bw.{N}"; save({"format_version": "1.19.0", "animation_controllers": {c: {"initial_state": "open", "states": st}}}, rp, "animation_controllers", f"bw_{N}.animation_controllers.json", indent=1)
    e = J(rp, "entity", f"bw_{N}.entity.json"); d = e["minecraft:client_entity"]["description"]; d["animations"] = {"live": f"animation.bw.{N}.live", **{n: f"animation.bw.{N}.{n}" for n in MOVES}, "beats": c}; d["scripts"]["animate"] = ["live", "beats"]; save(e, rp, "entity", f"bw_{N}.entity.json", indent=1)
    b = J(bp, "entities", f"{N}.json"); q = b["minecraft:entity"]["description"]["properties"]; q["bw:beat"] = {"type": "int", "range": [0, 6], "default": 0, "client_sync": True}; q["bw:heat"] = {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}; save(b, bp, "entities", f"{N}.json", indent=1)
    print(N, M.cubes(), "blocks,", len(M.B), "bones,", keys, "keys,", len(tex), "pictures")
if __name__ == "__main__": write(*sys.argv[1:3])
