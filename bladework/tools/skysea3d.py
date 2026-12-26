"""The sea in the sky (천해; azure.js), in the round: the painted sheet of tools/skysea_art.py over a dome of plates, upside down over the field, three hundred blocks from side to side, coming down to the horizon wherever they look.
It is laid in rings about the hub. Every ring draws in, all the time, to where the one within it was (each a certain part wider than the last, so that they always fit): so the swells truly run, from every side, to the place where the dragon
will come through; and each ring is as high as the swell is there. Out of the crests hang breakers, curling over. At the last it all comes down.
Space here: blocks, x to the wielder's right, y up, z ahead."""
import json, math, os, random, sys
import numpy as np
import dragon3d as D
SIZE = 6.0; U = 16 / SIZE; TAU = 2 * math.pi; TW = TH = 1024; PX = 10.24                             # (pixels to a block)
V = lambda *a: np.array(a, float); ss = lambda x: (lambda q: q * q * q * (q * (6 * q - 15) + 10))(np.clip(x, 0, 1))
F_ = np.array([-1, 1, -1.0])                                             # (as the file has it: x the other way, ahead -z)

class Mesh:
    """Bones and plates. A plate goes from corner to corner of a patch of the surface, and wears its patch of the picture on both sides."""
    def __init__(s): s.B = {}; s.A = {}
    def bone(s, n, parent, pivot): s.B[n] = dict(parent=parent, pivot=np.asarray(pivot, float) * F_ * U, rot=(0, 0, 0), cubes=[]); return n
    def plate(s, b, q, uv, thick=0.10, lap=1.04, wide=None):
        """q: corners (u0 v0), (u1 v0), (u1 v1), (u0 v1); uv: u0, v0, u1, v1 (pixels)."""
        q = [np.asarray(p, float) * F_ * U for p in q]; c = sum(q) / 4; X = (q[1] + q[2] - q[0] - q[3]) / 2; Z = (q[3] + q[2] - q[0] - q[1]) / 2; w = np.linalg.norm(X); X = X / w; Z = Z - X * (Z @ X); h = np.linalg.norm(Z); Z = Z / h; Y = np.cross(Z, X); F = np.stack([X, Y, Z], 1); F = D.yaw(0.12) @ F if abs(F[2, 0]) > 0.999999 else F
        u0, v0, u1, v1 = uv; mu, mv = (u1 - u0) * ((wide or lap) - 1) / 2, (v1 - v0) * (lap - 1) / 2; u0, u1, v0, v1 = u0 - mu, u1 + mu, v0 - mv, v1 + mv      # (where plates lap over one another they show the same piece of the picture)
        s.B[b]["cubes"].append(dict(c=c, s=V(w * (wide or lap), thick, h * lap), F=F, faces=[("down", (u0, v0, u1 - u0, v1 - v0), None), ("up", (u0, v1, u1 - u0, v0 - v1), None)]))
    def cubes(s): return sum(len(b["cubes"]) for b in s.B.values())
    def geo(s, name, bounds=(420, 160)):
        o = []; r3 = lambda a: [round(float(v), 3) for v in a]
        for n, b in s.B.items():
            d = {"name": n, "pivot": r3(b["pivot"])}; any(b["rot"]) and d.__setitem__("rotation", r3(b["rot"])); b["parent"] and d.__setitem__("parent", b["parent"]); C = []
            for q in b["cubes"]:
                e = {"origin": r3(q["c"] - q["s"] / 2), "size": r3(q["s"]), "uv": {f: {"uv": r3(uv[:2]), "uv_size": r3(uv[2:])} for f, uv, _ in q["faces"]}}; r = D.euler(q["F"])
                if any(abs(v) > 0.01 for v in r): e["pivot"] = r3(q["c"]); e["rotation"] = r
                C.append(e)
            if C: d["cubes"] = C
            o.append(d)
        return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.bw.{name}", "texture_width": TW, "texture_height": TH, "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1], "visible_bounds_offset": [0, 6, 0]}, "bones": o}]}

# ---------------------------------------------------------------- the sea: rings; how high it stands; its swell
HIT = 4.7; LIFE = 6.3; Q, R0, RINGS, SECT, PER, FLOW, CZ = 1.066, 15.0, 50, 72, 7, 1.0, -70.0      # (each ring so much wider than the last; the first; how many; plates to a ring; rings to a swell; rings a second; their middle, far behind the wielder: so that before them the crests come on all but straight)
def level(r): return 30.0 - 28.5 * ss((np.asarray(r, float) + CZ - 6) / 178)
def tall(r): return 3.6 * np.clip((270 - np.asarray(r, float)) / 110, 0.25, 1)
WAVE = V(-1.0, -0.10, 0.55, 0.35, -0.65, 0.15, 0.50)                            # (over a swell, ring by ring: down to a crest, and to a lesser one)
def rad(j, t): return R0 * Q ** (np.asarray(j, float) - FLOW * np.asarray(t, float))
def height(j, t): r = rad(j, t); return level(r) + tall(r) * WAVE[int(j) % PER]
def when(r): return 0.05 + 0.75 * np.minimum(1, np.abs(r + CZ) / 150) ** 0.8            # (it runs out from over the hub)
def coming(r, T, t0): return 9 * (1 - ss((T - t0) / 0.5)), 15 * np.maximum(0, T - HIT - 0.10 - 0.55 * np.minimum(1, np.abs(r + CZ) / 150)) ** 2      # (closes over; comes down)
def sea(M, T):
    M.bone("sea", None, (0, 0, 0)); A = M.A; A["sea"] = {}; PV = 448 / PER; PU = 960 / 12
    for k in range(RINGS):
        b = M.bone(f"ring{k}", "sea", (0, 0, CZ)); p = lambda j, a: (rad(j, 0) * math.sin(a), -4.0 * (j - k), CZ + rad(j, 0) * math.cos(a)); v = 32 + (k % PER) * PV      # (its crest at the crest of the picture)
        i = 0
        while i < SECT:                                                   # (all the way round: whoever looks back sees water too; behind them the plates are twice as broad)
            a0 = TAU * i / SECT; w = 1 if abs((a0 + math.pi) % TAU - math.pi) < 1.95 or i % 2 else 2; a1 = TAU * (i + w) / SECT; u = 32 + (i % 12) * PU if k >= 14 else 32 + (i % 24) * PU / 2; du = (PU if k >= 14 else PU / 2) * w; i += w
            if np.hypot(*(p(k, a0)[::2])) < 235: M.plate(b, [p(k, a0), p(k, a1), p(k + 1, a1), p(k + 1, a0)], (u, v, u + du, v + PV), thick=0.02, lap=1.04, wide=1.07)
        # (either edge comes and goes in its own time, the same for the ring beyond it: so that no sky shows between two rings while they close over, or fall)
        def edge(j): return height(j, T) + (lambda c: c[0] - c[1])(coming(rad(j, T), T, float(when(rad(j, 0)))))
        h0, h1 = edge(k), edge(k + 1); d = h0 - h1; d = np.where(np.abs(d) < 0.02, 0.02, d); s = Q ** (-FLOW * T); on = T >= float(when(rad(k + 0.5, 0))) - 1e-6
        A[b] = {"position": np.stack([0 * T, h0 * U, 0 * T], 1), "scale": np.stack([s, d / 4.0, s], 1) * on[:, None]}
    # the hub itself: no hole in it, but the last of the water, going round
    b = M.bone("hub", "sea", (0, 0, CZ)); w = R0 * 1.12
    for i in range(3): g = TAU * i / 12; c_ = [V(w * math.sqrt(2) * math.sin(g + e), 0.5 * i, CZ + w * math.sqrt(2) * math.cos(g + e)) for e in (-0.75 * math.pi, 0.75 * math.pi, 0.25 * math.pi, -0.25 * math.pi)]; M.plate(b, c_, (40 + 200 * i, 40, 384 + 200 * i, 384), thick=0.02, lap=1.0)
    h0 = height(0, T) + (lambda c: c[0] - c[1])(coming(rad(0, T), T, float(when(R0)))); s = Q ** (-FLOW * T); A[b] = {"position": np.stack([0 * T, (h0 + 0.4) * U, 0 * T], 1), "scale": np.stack([s, 0 * T + 1, s], 1) * (T >= float(when(R0)) - 1e-6)[:, None]}

# ---------------------------------------------------------------- the breakers
def across(i, n):
    """The i-th column of plates on the picture: `n` go across it, and it begins again."""
    i %= n; w = 960 / n; return 32 + i * w, 32 + (i + 1) * w
def profile(n, L, curl):
    """The way a breaker goes, from the crest it hangs on to its lip, `L` long: down, and over toward them (-z), and up again. (z, y) for n + 1 points."""
    s = np.linspace(0, 1, n + 1); a = np.radians(-22 + (112 + curl) * np.clip((s - 0.05) / 0.95, 0, 1) ** 1.35); d = L / n; mid = (a[1:] + a[:-1]) / 2; z = np.concatenate([[0], np.cumsum(-np.sin(mid) * d)]); y = np.concatenate([[0], np.cumsum(-np.cos(mid) * d)]); return np.stack([z, y], 1)
def roller(M, T, name, art, ring, L, seed, beat, ph, foam_, curl=-22, n=5, to=110, step=2.75):
    """A whole crest that rears and curls over, from one side of the sky to the other: head beside head of it, broad and round (`beat` of them to a radian, or six of that; `ph`: where the greatest is, degrees), nowhere cut off; it runs in with its ring. Its face is the same water as the rest; `foam_`: how high the foam of its lip is, blocks."""
    r = random.Random(seed); P = profile(n, L, curl); A = M.A; h0 = float(height(ring, 0)); R_ = float(rad(ring, 0)); top = 512 + 256 * art; o = r.randrange(12); cols = int(round(2 * to / step)); an = np.linspace(-to, to, cols + 1); root = prev = M.bone(name, None, (0, h0, CZ))
    hd = []; q = -88 - 6.0                                                # (its heads: no two as broad, as high, or as far apart)
    while q < 88 + 10: w_ = r.uniform(5, 15) * 9 / beat; hd.append((q, w_, r.uniform(0.30, 1.0), r.uniform(0.55, 1.6))); q += w_ * r.uniform(1.5, 2.9)
    hd.append((ph, 11 * 9 / beat, 1.0, 1.3))
    def how(q): return 0.34 + 0.66 * math.tanh(1.25 * sum(m * math.exp(-abs((q - c) / (w * (k if q > c else 1 / k))) ** 2.2) for c, w, m, k in hd)) + 0.025 * math.sin(math.radians(q) * 47 + seed)
    def ends(q): return 0.04 + 0.96 * float(ss((to - abs(q)) / 34))       # (it goes down into the swell at either end)
    def at(q, k): a = math.radians(q); t = how(q) * ends(q); d = R_ + P[k, 0] * (0.45 + 0.55 * t); return V(d * math.sin(a), h0 + 0.5 + P[k, 1] * t + (k == 0) * 0.6 + 0.35 * L / 27 * (k > 0) * math.sin(a * 9 + seed + k), CZ + d * math.cos(a))
    t0 = float(when(R_)) + 0.1; s = Q ** (-FLOW * T)
    for k in range(n):
        b = M.bone(f"{name}_{k}", prev, (0, h0 + 1.0 + P[k, 1] * 0.6, CZ)); prev = b; v0, v1 = (32 + min(256, 11 * L) * w / n for w in (k, k + 1))
        for i in range(cols): u0, u1 = across(i + o, 16); M.plate(b, [at(an[i], k), at(an[i + 1], k), at(an[i + 1], k + 1), at(an[i], k + 1)], (u0, v0, u1, v1), thick=0.08, lap=1.03)
        A[b] = {"position": np.stack([0 * T, 0.05 * L * np.sin(TAU * T / 2.4 + ph - 0.7 * k) * (k > 0) * U / n * 2, 0 * T], 1)}
    # the foam that breaks along the lip, before the face: it is turned to them, and as high as it is broad on the picture (drawn out along the crest by a third, and more far off), so it is never drawn out; and it surges, wave by wave in its own time
    m = max(4, min(16, round(960 * foam_ * (1.35 if R_ < 130 else 1.8) / (R_ * math.radians(step) * 170)))); H = foam_ * 254 / 170
    def hang(q, up): c = sum(at(q + e, n) for e in (-8, -4, 0, 4, 8)) / 5; a = math.radians(q); dy = H * ends(q) * (0.58 if up else -0.42); back = -0.6 - 0.05 * H; return c + V(back * math.sin(a), dy, back * math.cos(a))
    b = M.bone(f"{name}_foam", prev, (0, h0 + 0.5 + 0.8 * P[n, 1], CZ)); A[b] = {"scale": np.stack([0 * T + 1, 1 + 0.13 * np.sin(TAU * T / 1.7 + 2 * ph), 0 * T + 1], 1)}
    for i in range(cols): u0, u1 = across(i + o, m); M.plate(b, [hang(an[i], 1), hang(an[i + 1], 1), hang(an[i + 1], 0), hang(an[i], 0)], (u0, top + 1, u1, top + 255), thick=0.06, lap=1.0, wide=1 + 0.017 * m)
    R = rad(ring, T); up, dn = coming(R, T, t0); grow = 0.12 + 0.88 * ss((T - t0) / 1.1); on = T >= t0 - 1e-6; A[root] = {"position": np.stack([0 * T, (height(ring, T) - h0 + up - dn) * U, 0 * T], 1), "scale": np.stack([s, grow, s], 1) * on[:, None]}
ROLLERS = [  # which foam, the ring it hangs on, how long, how close its heads are, and where, how high the foam: rank behind rank, each one's heads between those of the next
    (0, 25, 8, 6, -20, 5), (1, 28, 8, 6, 26, 5), (0, 32, 24, 4.5, -9, 11, 8, 7), (1, 35, 17, 7, 19, 7.5), (0, 39, 16, 9, -21, 6), (1, 42, 12, 11, 14, 4.5)]      # (the third is the great one: it is before them all the while)
def sky_sea():
    M = Mesh(); T = np.arange(0, LIFE + 1e-6, 1 / 30); sea(M, T)
    for i, (art, ring, L, beat, ph, *more) in enumerate(ROLLERS): roller(M, T, f"w{i}", art, ring, L, 11 * i + 3, beat, ph, *more)
    return M, T
def pose(M, T, t):
    i = min(len(T) - 1, int(round(t / T[1]))); o = {}
    for b, c in M.A.items():
        o[b] = tuple(c["rotation"][i]) if "rotation" in c else (0, 0, 0)
        if "scale" in c: o[("scale", b)] = np.where(np.abs(c["scale"][i]) < 1e-4, 1e-4, c["scale"][i])
        if "position" in c: o[("position", b)] = c["position"][i]
    return o
def world(B, p):
    """As dragon3d._world, with the bones' own shifts."""
    out = {}
    def w(n):
        if n in out: return out[n]
        b = B[n]; q = D.flip(b["pivot"]); s = np.asarray(p.get(("position", n), (0, 0, 0)), float) * [1, 1, 1]; X = D._mat(np.eye(3), q + s) @ D._mat(D._rot(*(np.asarray(p.get(n, (0, 0, 0)), float) + b["rot"])) * p.get(("scale", n), 1.0), np.zeros(3)) @ D._mat(np.eye(3), -q); out[n] = (w(b["parent"]) @ X) if b["parent"] else X; return out[n]
    for n in B: w(n)
    return out
def verts(M, p):
    """-> corners (blocks: right, up, and away is -z), picture coordinates, quads."""
    W = world(M.B, p); VV, UV, Q = [], [], []
    for n, b in M.B.items():
        if np.abs(W[n][:3, 0]).max() < 1e-3: continue
        for q in b["cubes"]:
            nm, (u, v, w, h), _ = q["faces"][0]; loc = np.array(D.CORN[nm], float) * q["s"] / 2; r = (q["c"] + loc @ q["F"].T) * [-1, 1, 1]; i = 4 * len(VV); VV.append((W[n][:3, :3] @ r.T).T + W[n][:3, 3]); e = 0.02; UV.append([[u + e, v - e * np.sign(-h)], [u + w - e * np.sign(w), v - e * np.sign(-h)], [u + w - e * np.sign(w), v + h - e * np.sign(h)], [u + e, v + h - e * np.sign(h)]]); Q.append([i, i + 1, i + 2, i + 3])
    return np.concatenate(VV) / U, np.concatenate(UV), np.array(Q)

# ---------------------------------------------------------------- into the packs
def thin(T, X, tol):
    """Of a track, only the keys it needs to be drawn with straight lines, nowhere further than `tol` from what it is."""
    keep = {0, len(T) - 1}; todo = [(0, len(T) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        w = ((T[a + 1:b] - T[a]) / (T[b] - T[a]))[:, None]; e = np.abs(X[a + 1:b] - (X[a] * (1 - w) + X[b] * w)).max(1); k = int(e.argmax())
        if e[k] > tol: keep.add(a + 1 + k); todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)
def animation(M, T, name="sky_sea"):
    """The bones' tracks, and the whole of it turned the way the wielder faces."""
    B = {}; f = lambda v: float(f"{v:.5g}")
    for b, c in M.A.items():
        o = {}
        for what, tol in (("position", 0.06), ("scale", 0.0006)):
            if what not in c: continue
            X = np.asarray(c[what], float); X = np.maximum(X, 0.0001) if what == "scale" else X; K = thin(T, X, tol); o[what] = {f"{T[k]:.3f}": [f(v) for v in X[k]] for k in K} if len(K) > 2 or np.abs(np.ptp(X, 0)).max() > tol else [f(v) for v in X[0]]
        if o: B[b] = o
    B["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}; return {"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": {"animation_length": round(float(T[-1]), 3), "loop": "hold_on_last_frame", "bones": B}}}
def write(rp, bp, name="sky_sea"):
    import skysea_art; M, T = sky_sea(); M.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **M.B}
    for n, b in M.B.items():
        if b["parent"] is None and n != "facing": b["parent"] = "facing"
    load = lambda *p: open(os.path.join(*p), encoding="utf-8").read(); save = lambda o, *p, **k: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, **k); tight = dict(separators=(",", ":"))
    save(M.geo(name), rp, "models", "entity", f"bw_{name}.geo.json", **tight); save(animation(M, T, name), rp, "animations", f"bw_{name}.animation.json", **tight); skysea_art.picture().save(os.path.join(rp, "textures", "entity", f"bw_{name}.png"), optimize=True)
    e = json.loads(load(rp, "entity", "bw_azure_flight.entity.json").replace("azure_flight", name)); d = e["minecraft:client_entity"]["description"]; d["textures"] = {"default": f"textures/entity/bw_{name}"}; d["render_controllers"] = ["controller.render.bw.effect3d_lit"]; save(e, rp, "entity", f"bw_{name}.entity.json", indent=1)
    b = json.loads(load(bp, "entities", "great_wave.json").replace("great_wave", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = LIFE + 0.1; save(b, bp, "entities", f"{name}.json", indent=1)
    for l, w in (("en_US", "The Sea in the Sky"), ("ko_KR", "천해")):
        t = load(rp, "texts", l + ".lang")
        if f"entity.bw:{name}.name=" not in t: open(os.path.join(rp, "texts", l + ".lang"), "w", encoding="utf-8").write(t.rstrip("\n") + f"\nentity.bw:{name}.name={w}\n")
    return M
if __name__ == "__main__": M = write(*sys.argv[1:3]); print(M.cubes(), "plates,", len(M.B), "bones")
