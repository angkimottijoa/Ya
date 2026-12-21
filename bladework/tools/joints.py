"""Give every Arcania monster elbows and knees.

Most Arcania mob models have one bone per limb (arm_l, leg_l, leg_fl, leg_l1 ...),
so a sword swing is a stiff stick and a walk is a pair of pendulums. This patch,
run on the unpacked Arcania RP at build time:

1. Splits each single-bone limb at its middle into the old bone (upper part) and a
   new child bone `<limb>_jt` (lower part) pivoted at the elbow / knee. A cube that
   crosses the joint is cut in two; the cut pieces get per-face UVs taken from the
   cube's box UV so the texture is unchanged. Bones and locators hanging off the
   lower half (held weapons, hands) move to the new bone so they follow the forearm.
2. Gives the new bone a small rest bend (geometry bind rotation).
3. Adds a track for `<limb>_jt` to every animation that moves `<limb>`: the joint
   bends by an amount driven by the parent's swing (wind-up bends the elbow, a
   forward step bends the knee), so every existing clip gains joint motion.

Old bone names stay, so every original animation still drives the same parts.
"""
import collections
import glob
import json
import math
import os
import re

SUFFIX = "_jt"
LIMB = re.compile(r"^(arm_[lr]|leg_[lr]|leg_[fb][lr]|leg_[lr][1-4])$", re.I)
JOINTED = re.compile(r"fore|shin|low|knee|hand|paw|foot", re.I)
SKIP_ENT = {"rpg:player", "minecraft:player", "rpg:npc"}

# kind -> (rest bend deg, desired bend direction for the lower part, flex(px, py, pz) -> deg)
KINDS = {
    "arm":   (10, (0, 0, -1), lambda p: ("max-", p[0], 0.35)),   # forearm swings forward/up
    "leg":   (3,  (0, 0, 1),  lambda p: ("knee", p[0], 0)),       # shin trails back
    "fleg":  (4,  (0, 0, 1),  lambda p: ("max-", p[0], 0.6)),
    "hleg":  (6,  (0, 0, -1), lambda p: ("max-", p[0], 0.6)),
    "spider": (12, (0, -1, 0), lambda p: ("abs", p[2], 0.5)),     # lower leg droops to the ground
}


def kind_of(name):
    n = name.lower()
    if n.startswith("arm_"):
        return "arm"
    if re.match(r"leg_[lr]\d", n):
        return "spider"
    if re.match(r"leg_f", n):
        return "fleg"
    if re.match(r"leg_b", n):
        return "hleg"
    return "leg"


def load(path):
    t = open(path, encoding="utf-8").read()
    try:
        return json.loads(t)
    except ValueError:
        return json.loads(re.sub(r"(?m)^\s*//[^\n]*", "", t))


# ---------- rotation in Bedrock's raw model space ----------
def _rot_bb(v, r):
    """Right-handed XYZ-euler rotation applied X, then Y, then Z (three.js order 'ZYX')."""
    x, y, z = v
    a, b, c = (math.radians(t) for t in r)
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
    x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
    return (x, y, z)


def rot_raw(v, r):
    """Rotate a raw-Bedrock vector by a raw-Bedrock euler (Blockbench flips x and negates rx, ry)."""
    if not r or not any(r):
        return tuple(v)
    x, y, z = _rot_bb((-v[0], v[1], v[2]), (-r[0], -r[1], r[2]))
    return (-x, y, z)


def rot_point(p, r, pivot):
    if not r or not any(r):
        return tuple(p)
    d = rot_raw([p[i] - pivot[i] for i in range(3)], r)
    return tuple(d[i] + pivot[i] for i in range(3))


def is_rot(c):
    return bool(c.get("rotation")) and any(c["rotation"])


def center(c):
    o, s = c["origin"], c["size"]
    loc = [o[i] + s[i] / 2 for i in range(3)]
    return rot_point(loc, c.get("rotation"), c.get("pivot", loc)) if is_rot(c) else tuple(loc)


# ---------- UV ----------
def box_faces(c):
    """Per-face UV equal to the cube's box UV (Blockbench's mapping, as exported for Bedrock)."""
    u, v = c["uv"]
    w, h, d = (math.floor(t + 1e-7) for t in c["size"])
    f = {
        "east":  ([u, v + d], [d, h]),
        "west":  ([u + d + w, v + d], [d, h]),
        "north": ([u + d, v + d], [w, h]),
        "south": ([u + 2 * d + w, v + d], [w, h]),
        "up":    ([u + d, v], [w, d]),
        "down":  ([u + d + w, v + d], [w, -d]),
    }
    if c.get("mirror"):
        f["east"], f["west"] = f["west"], f["east"]
        for k in ("east", "west", "north", "south", "up", "down"):
            (a, b), (sa, sb) = f[k]
            f[k] = ([a + sa, b], [-sa, sb])
    return {k: {"uv": list(a), "uv_size": list(s)} for k, (a, s) in f.items()}


# For a cut along axis k: face -> (uv component, end of the cube where the face param starts)
PARAM = {
    1: {"north": (1, "max"), "south": (1, "max"), "east": (1, "max"), "west": (1, "max")},
    0: {"north": (0, "min"), "south": (0, "max"), "up": (0, "min"), "down": (0, "min")},
    2: {"east": (0, "max"), "west": (0, "min"), "up": (1, "max"), "down": (1, "max")},
}
CAPS = {0: ("east", "west"), 1: ("down", "up"), 2: ("north", "south")}  # (min side, max side)


def _param_range(from_end, part, frac_lo):
    """Fraction range [a, b] of the face param (0 = param start) covered by piece `part`."""
    if from_end == "min":       # param starts at the low end of the axis
        return (0.0, frac_lo) if part == "lo" else (frac_lo, 1.0)
    return (1.0 - frac_lo, 1.0) if part == "lo" else (0.0, 1.0 - frac_lo)


def cut_cube(c, k, at):
    o, s = c["origin"], c["size"]
    lo_len = at - o[k]
    frac_lo = lo_len / s[k]
    faces = c["uv"] if isinstance(c.get("uv"), dict) else box_faces(c)
    out = []
    for part in ("lo", "hi"):
        p = {kk: json.loads(json.dumps(vv)) for kk, vv in c.items() if kk not in ("uv", "mirror")}
        p["origin"] = list(o)
        p["size"] = list(s)
        if part == "lo":
            p["size"][k] = lo_len
        else:
            p["origin"][k] = at
            p["size"][k] = s[k] - lo_len
        pf = {}
        for name, fc in faces.items():
            fc = json.loads(json.dumps(fc))
            if name in PARAM[k]:
                comp, from_end = PARAM[k][name]
                a, b = _param_range(from_end, part, frac_lo)
                size = fc["uv_size"][comp]
                fc["uv"][comp] = round(fc["uv"][comp] + size * a, 4)
                fc["uv_size"][comp] = round(size * (b - a), 4)
            pf[name] = fc
        p["uv"] = pf
        out.append(p)
    return out


# ---------- geometry ----------
def bend_axis(seg, want, rest):
    """Euler axis and sign that swings the segment direction `seg` toward `want`."""
    best = None
    for ax in range(3):
        for sg in (1, -1):
            r = [0, 0, 0]
            r[ax] = 20 * sg
            v = rot_raw(seg, r)
            gain = sum(v[i] * want[i] for i in range(3)) - sum(seg[i] * want[i] for i in range(3))
            if best is None or gain > best[0]:
                best = (gain, ax, sg)
    return best[1], best[2]


def split_limb(geo, b, kids):
    cubes = b.get("cubes") or []
    if not cubes:
        return None
    piv = b.get("pivot", [0, 0, 0])
    main = max(cubes, key=lambda c: (max(c["size"]), c["size"][0] * c["size"][1] * c["size"][2]))
    if not is_rot(main):
        # axis-aligned limb: joint plane halfway along the direction the limb reaches from its pivot
        boxes = [c for c in cubes if not is_rot(c)]
        lo = [min(c["origin"][i] for c in boxes) for i in range(3)]
        hi = [max(c["origin"][i] + c["size"][i] for c in boxes) for i in range(3)]
        reach = [max(abs(hi[i] - piv[i]), abs(lo[i] - piv[i])) for i in range(3)]
        k = max(range(3), key=lambda i: reach[i])
        far_is_hi = abs(hi[k] - piv[k]) > abs(lo[k] - piv[k])
        near = min(max(piv[k], lo[k]), hi[k])
        far = hi[k] if far_is_hi else lo[k]
        L = abs(far - near)
        if L < 4:
            return None
        at = near + (1 if far_is_hi else -1) * math.floor(L / 2 + 0.5)
        span = [c for c in boxes if c["origin"][k] <= at <= c["origin"][k] + c["size"][k]] or boxes
        joint = [round(sum(c["origin"][i] + c["size"][i] / 2 for c in span) / len(span), 4) for i in range(3)]
        joint[k] = at
        seg = [0, 0, 0]
        seg[k] = 1 if far_is_hi else -1
    else:
        # rotated limb (spider legs): cut the main cube in its own frame
        k = max(range(3), key=lambda i: main["size"][i])
        L = main["size"][k]
        if L < 4:
            return None
        o = main["origin"]
        lo_c = [o[i] + main["size"][i] / 2 for i in range(3)]
        hi_c = list(lo_c)
        lo_c[k], hi_c[k] = o[k], o[k] + L
        rp = main.get("pivot", lo_c)
        lo_w, hi_w = rot_point(lo_c, main["rotation"], rp), rot_point(hi_c, main["rotation"], rp)
        far_is_hi = sum((hi_w[i] - piv[i]) ** 2 for i in range(3)) > sum((lo_w[i] - piv[i]) ** 2 for i in range(3))
        near = o[k] if far_is_hi else o[k] + L
        half = math.floor(L / 2 + 0.5)
        at = near + half if far_is_hi else near - half
        joint_loc = list(lo_c)
        joint_loc[k] = at
        joint = [round(t, 4) for t in rot_point(joint_loc, main["rotation"], rp)]
        far_w = hi_w if far_is_hi else lo_w
        seg = [far_w[i] - joint[i] for i in range(3)]
        n = math.sqrt(sum(t * t for t in seg)) or 1
        seg = [t / n for t in seg]

    def far_side(p):
        return sum((p[i] - joint[i]) * seg[i] for i in range(3)) > 1e-6

    upper, lower = [], []
    main_rot = main.get("rotation") if is_rot(main) else None
    for c in cubes:
        same_frame = (not is_rot(c) and not main_rot) or (
            main_rot and is_rot(c) and c["rotation"] == main["rotation"] and c.get("pivot") == main.get("pivot"))
        lo_k, hi_k = c["origin"][k], c["origin"][k] + c["size"][k]
        if same_frame and lo_k + 0.99 <= at <= hi_k - 0.99:
            a, bb = cut_cube(c, k, at)
            (lower if far_is_hi else upper).append(bb)
            (upper if far_is_hi else lower).append(a)
        else:
            (lower if far_side(center(c)) else upper).append(c)
    if not lower or not upper:
        return None
    kind = kind_of(b["name"])
    rest, want, _ = KINDS[kind]
    if abs(sum(seg[i] * want[i] for i in range(3))) > 0.7:   # limb points along the bend direction
        want = (0, 1, 0) if kind == "arm" else (0, -1, 0)
    ax, sg = bend_axis(seg, want, rest)
    nb = {"name": b["name"] + SUFFIX, "parent": b["name"], "pivot": joint, "cubes": lower}
    r = [0, 0, 0]
    r[ax] = rest * sg
    nb["rotation"] = r
    b["cubes"] = upper
    # children / locators on the far side follow the lower bone
    for ch in kids.get(b["name"], []):
        if far_side(ch.get("pivot", piv)):
            ch["parent"] = nb["name"]
    locs = b.get("locators")
    if isinstance(locs, dict):
        move = {kk: vv for kk, vv in locs.items()
                if far_side(vv if isinstance(vv, list) else vv.get("offset", piv))}
        if move:
            nb["locators"] = move
            for kk in move:
                del locs[kk]
    return nb, kind, ax, sg


def patch_geometry(geo):
    bones = geo.get("bones", [])
    names = {b["name"] for b in bones}
    kids = collections.defaultdict(list)
    for b in bones:
        kids[b.get("parent")].append(b)
    out = []
    for b in list(bones):
        n = b["name"]
        if not LIMB.match(n) or n + SUFFIX in names:
            continue
        if any(JOINTED.search(ch["name"]) for ch in kids[n]):
            continue
        if b.get("parent") and LIMB.match(b["parent"]):
            continue
        r = split_limb(geo, b, kids)
        if r:
            nb, kind, ax, sg = r
            bones.insert(bones.index(b) + 1, nb)
            out.append((n, kind, ax, sg))
    return out


# ---------- animation ----------
def _num(v):
    return isinstance(v, (int, float))


def flex_expr(kind, px, py, pz):
    """Bend amount (deg, >= 0) from the parent bone's rotation channels (numbers or molang)."""
    if kind == "arm":
        src, f = px, lambda e: f"math.max(0, -({e})) * 0.35"
        num = lambda x: max(0, -x) * 0.35
    elif kind == "leg":
        src, f = px, lambda e: f"math.max(0, -({e})) * 0.8 + math.max(0, {e}) * 0.15"
        num = lambda x: max(0, -x) * 0.8 + max(0, x) * 0.15
    elif kind in ("fleg", "hleg"):
        src, f = px, lambda e: f"math.max(0, -({e})) * 0.6"
        num = lambda x: max(0, -x) * 0.6
    else:
        src, f = pz, lambda e: f"math.abs({e}) * 0.5"
        num = lambda x: abs(x) * 0.5
    if _num(src):
        v = num(src)
        return round(v, 3) if v else 0
    if isinstance(src, str) and src.strip() not in ("", "0"):
        return f(src)
    return 0


def _chan(vec):
    if isinstance(vec, (int, float, str)):
        return (vec, vec, vec)
    return tuple(vec) + (0,) * (3 - len(vec))


def _derive(vec, kind, ax, sg):
    px, py, pz = _chan(vec)
    e = flex_expr(kind, px, py, pz)
    if e == 0:
        return None
    if isinstance(ax, str):  # per-entity bend direction: v.jt_<limb>_x/y/z set at spawn
        return [f"({e}) * v.jt_{ax}_{c}" for c in "xyz"]
    if isinstance(e, str):
        e = f"({e}) * {sg}" if sg > 0 else f"-({e})"
    else:
        e = round(e * sg, 3)
    out = [0, 0, 0]
    out[ax] = e
    return out


def derive_track(rot, kind, ax, sg):
    if isinstance(rot, dict):
        frames, live = {}, False
        for t, kv in rot.items():
            if isinstance(kv, dict):
                nk = {}
                for side in ("pre", "post"):
                    if side in kv:
                        d = _derive(kv[side], kind, ax, sg)
                        nk[side] = d or [0, 0, 0]
                        live |= d is not None
                if "lerp_mode" in kv:
                    nk["lerp_mode"] = kv["lerp_mode"]
                frames[t] = nk
            else:
                d = _derive(kv, kind, ax, sg)
                frames[t] = d or [0, 0, 0]
                live |= d is not None
        return frames if live else None
    return _derive(rot, kind, ax, sg)


def patch_animation(anim, plan):
    """plan: limb name -> (kind, ax, sg). Adds <limb>_jt tracks; returns tracks added."""
    added = 0
    bones = anim.get("bones")
    if not isinstance(bones, dict):
        return 0
    for name, tr in list(bones.items()):
        p = plan.get(name)
        if not p or name + SUFFIX in bones or not isinstance(tr, dict) or "rotation" not in tr:
            continue
        d = derive_track(tr["rotation"], *p)
        if d is not None:
            bones[name + SUFFIX] = {"rotation": d}
            added += 1
    return added


# ---------- driver ----------
def patch_rp(rp):
    ents = []
    for f in glob.glob(os.path.join(rp, "entity", "**", "*.json"), recursive=True):
        try:
            d = load(f)["minecraft:client_entity"]["description"]
        except (ValueError, KeyError):
            continue
        ents.append(d)
    skip_geo = {g for d in ents if d.get("identifier") in SKIP_ENT for g in d.get("geometry", {}).values()}
    used = {g for d in ents for g in d.get("geometry", {}).values()} - skip_geo

    per_geo, n_limbs, n_files = {}, 0, 0
    for f in glob.glob(os.path.join(rp, "models", "entity", "**", "*.json"), recursive=True):
        try:
            j = load(f)
        except ValueError:
            continue
        changed = False
        for g in j.get("minecraft:geometry", []):
            gid = g.get("description", {}).get("identifier")
            if gid not in used:
                continue
            r = patch_geometry(g)
            if r:
                per_geo[gid] = r
                n_limbs += len(r)
                changed = True
        if changed:
            n_files += 1
            json.dump(j, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # Which animations play on which geometries -> per-animation bend plan (majority per limb name)
    anim_plan = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for d in ents:
        geos = [g for g in d.get("geometry", {}).values() if g in per_geo]
        if not geos:
            continue
        for aid in d.get("animations", {}).values():
            for g in geos:
                for limb, kind, ax, sg in per_geo[g]:
                    anim_plan[aid][limb][(kind, ax, sg)] += 1
    conflicts, n_tracks, var_limbs = 0, 0, set()
    for f in glob.glob(os.path.join(rp, "animations", "**", "*.json"), recursive=True):
        try:
            j = load(f)
        except ValueError:
            continue
        changed = False
        for aid, anim in j.get("animations", {}).items():
            if aid not in anim_plan:
                continue
            plan = {}
            for limb, cnt in anim_plan[aid].items():
                if len({(ax, sg) for _, ax, sg in cnt}) > 1:
                    conflicts += 1
                    var_limbs.add(limb)
                    plan[limb] = (cnt.most_common(1)[0][0][0], limb, 0)
                else:
                    plan[limb] = cnt.most_common(1)[0][0]
            a = patch_animation(anim, plan)
            if a:
                n_tracks += a
                changed = True
        if changed:
            json.dump(j, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # Entities whose animations bend a limb per entity: set the direction variables at spawn
    n_init = 0
    for f in glob.glob(os.path.join(rp, "entity", "**", "*.json"), recursive=True):
        try:
            j = load(f)
            d = j["minecraft:client_entity"]["description"]
        except (ValueError, KeyError):
            continue
        sets = []
        for g in d.get("geometry", {}).values():
            for limb, kind, ax, sg in per_geo.get(g, []):
                if limb in var_limbs:
                    sets.append(" ".join(f"v.jt_{limb}_{c} = {sg if i == ax else 0};" for i, c in enumerate("xyz")))
        if sets:
            sc = d.setdefault("scripts", {})
            init = sc.get("initialize", [])
            sc["initialize"] = (init if isinstance(init, list) else [init]) + sets
            json.dump(j, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            n_init += 1
    return {"geometries": len(per_geo), "var_entities": n_init, "files": n_files, "joints": n_limbs,
            "tracks": n_tracks, "conflicts": conflicts}


if __name__ == "__main__":
    import sys
    print(patch_rp(sys.argv[1]))
