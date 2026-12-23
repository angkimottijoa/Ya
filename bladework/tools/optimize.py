#!/usr/bin/env python3
"""Lightens a finished resource pack without changing how it looks (lag, v6.17). In place, and safe to run twice. Run by build.py on RP before it is zipped,
and by build_arcania.py (thin and pack only) on the Line Age pack.
  crop   the empty rows and columns of a model's skin past the last one any face uses (and the geometry's texture size with them)
  same   pictures that are the same dot for dot are kept once
  thin   keyframes that lie on the straight line between their neighbours, to within TOL, are left out (the game draws that very line)
  pack   the big JSON files without their white space
"""
import glob, hashlib, json, math, os, re, sys
from collections import defaultdict
from PIL import Image

TOL = {"rotation": 0.06, "position": 0.012, "scale": 0.0015}      # degrees; sixteenths of a block; parts
GRID = 16


def load(p):
    s = open(p, encoding="utf-8-sig").read()
    try: return json.loads(s)
    except json.JSONDecodeError: return json.loads(re.sub(r"^\s*//.*$", "", s, flags=re.M))


def save(p, j): open(p, "w", encoding="utf-8").write(json.dumps(j, ensure_ascii=False, separators=(",", ":")))


def reach(m):
    """The last column and row of the skin any face of the geometry uses."""
    X = Y = 0
    for b in m.get("bones", []):
        for c in b.get("cubes", []):
            u, s = c.get("uv"), [math.floor(abs(v)) for v in c["size"]]
            if isinstance(u, dict):
                for q in u.values():
                    (a, b_), (w, h) = q["uv"], q.get("uv_size", (0, 0)); X, Y = max(X, a, a + w), max(Y, b_, b_ + h)
            elif u: X, Y = max(X, u[0] + 2 * (s[0] + s[2])), max(Y, u[1] + s[1] + s[2])
        if b.get("poly_mesh") or b.get("texture_meshes"): return None
    return X, Y


def crop(rp):
    geo, files, users, skins, saved = {}, {}, defaultdict(set), defaultdict(set), 0
    for f in glob.glob(rp + "/models/**/*.json", recursive=True):
        j = files[f] = load(f)
        for m in j.get("minecraft:geometry", []): geo[m["description"]["identifier"]] = (f, m)
    for d in ("entity", "attachables"):
        for f in glob.glob(f"{rp}/{d}/**/*.json", recursive=True):
            e = next(v for k, v in load(f).items() if k != "format_version")["description"]
            for t in e.get("textures", {}).values():
                for g in e.get("geometry", {}).values(): users[t].add(g); skins[g].add(t)
    done, dirty = set(), set()
    for g0 in list(skins):                                                       # (all the geometries and skins that hang together are cut alike)
        if g0 in done: continue
        G, T, todo = {g0}, set(), [g0]
        while todo:
            for t in skins[todo.pop()]:
                if t not in T:
                    T.add(t)
                    for g in users[t]:
                        if g not in G: G.add(g); todo.append(g)
        done |= G
        if any(g not in geo for g in G): continue
        D = {(geo[g][1]["description"].get("texture_width"), geo[g][1]["description"].get("texture_height")) for g in G}; R = [reach(geo[g][1]) for g in G]
        if len(D) != 1 or None in R or None in next(iter(D)): continue
        tw, th = next(iter(D)); nw, nh = (min(o, max(GRID, math.ceil(max(r[i] for r in R) / GRID) * GRID)) for i, o in enumerate((tw, th)))
        if nw * nh > 0.94 * tw * th: continue
        ims = {}
        for t in T:
            p = f"{rp}/{t}.png"
            if not os.path.exists(p): ims = None; break
            im = Image.open(p); w, h = im.size
            if w * nw % tw or h * nh % th: ims = None; break
            ims[p] = (im, w * nw // tw, h * nh // th)
        if not ims: continue
        for p, (im, w, h) in ims.items(): saved += 4 * (im.size[0] * im.size[1] - w * h); im = im.crop((0, 0, w, h)); im.save(p, optimize=False)
        for g in G: f, m = geo[g]; m["description"]["texture_width"], m["description"]["texture_height"] = nw, nh; dirty.add(f)
    for f in dirty: save(f, files[f])
    return saved


def same(rp):
    by, saved = defaultdict(list), 0
    for d in ("entity", "particle"):
        for f in sorted(glob.glob(f"{rp}/textures/{d}/**/*.png", recursive=True)): im = Image.open(f).convert("RGBA"); by[hashlib.sha1(repr(im.size).encode() + im.tobytes()).digest()].append((f, im.size))
    to = {}
    for fs in by.values():
        for f, (w, h) in fs[1:]: to[os.path.relpath(f, rp)[:-4].replace(os.sep, "/")] = os.path.relpath(fs[0][0], rp)[:-4].replace(os.sep, "/"); saved += 4 * w * h
    if not to: return 0
    pat = re.compile('"(' + "|".join(re.escape(k) for k in to) + ')"')
    for f in glob.glob(rp + "/**/*.json", recursive=True):
        s = open(f, encoding="utf-8").read(); n = pat.sub(lambda m: f'"{to[m.group(1)]}"', s)
        if n != s: open(f, "w", encoding="utf-8").write(n)
    for k in to: os.remove(f"{rp}/{k}.png")
    return saved


def nums(v):
    v = v if isinstance(v, list) else [v] * 3
    return v if len(v) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) else None


def thin(ch, tol):
    try: K = sorted(((float(t), nums(v)) for t, v in ch.items()), key=lambda k: k[0])
    except ValueError: return ch
    if len(K) < 3 or any(v is None for _, v in K): return ch
    keep, stack = {0, len(K) - 1}, [(0, len(K) - 1)]
    while stack:
        a, b = stack.pop(); (ta, va), (tb, vb) = K[a], K[b]; worst, at = tol, None
        for i in range(a + 1, b):
            t, v = K[i]; u = (t - ta) / (tb - ta); d = max(abs(va[c] + (vb[c] - va[c]) * u - v[c]) for c in range(3))
            if d > worst: worst, at = d, i
        if at is not None: keep.add(at); stack += [(a, at), (at, b)]
    names = {float(t): t for t in ch}; return {names[K[i][0]]: ch[names[K[i][0]]] for i in sorted(keep)}


def thinned(rp):
    was = now = 0
    for f in glob.glob(rp + "/animations/**/*.json", recursive=True):
        j = load(f)
        for a in j.get("animations", {}).values():
            for b in (a.get("bones") or {}).values():
                for k, ch in list(b.items()):
                    if k in TOL and isinstance(ch, dict) and "lerp_mode" not in ch: n = thin(ch, TOL[k]); was += len(ch); now += len(n); b[k] = n
        save(f, j)
    return was, now


def pack(rp):
    for f in glob.glob(rp + "/**/*.json", recursive=True):
        if os.path.getsize(f) > 20000 and os.sep + "ui" + os.sep not in f: save(f, load(f))


def light(rp, pictures=True):
    out = []
    if pictures: out += [f"empty skin cut {crop(rp) / 1e6:.0f} MB", f"doubles {same(rp) / 1e6:.0f} MB"]
    a, b = thinned(rp); out.append(f"keyframes {a} -> {b}"); pack(rp); return ", ".join(out)


if __name__ == "__main__": print(light(sys.argv[1], "--anims" not in sys.argv))
