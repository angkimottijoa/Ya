"""Nothing hidden, cut or laid over something else: every dumped window, as it is and with its longest contents, at the sizes of tablets and telephones. python3 uicheck.py <rp> <forms.json> [WxH ...]"""
import copy, json, os, re, sys
from multiprocessing import Pool
from uiview import Pack, View
SIZES = ["455x341", "468x216", "427x240", "390x293", "585x270", "480x320"]
def stuffed(f):                                           # the same window, as full as it can get
    f = copy.deepcopy(f); f["name"] += "+"; home = "[HOME]" in f["title"]; n = 0
    for b in f["buttons"]:
        m = re.match(r"((?:\[[A-Z]+\d?\])+)", b[0]); m = m[1] if m else ""; body = b[0][len(m):]
        if "[C]" in m: b[0] = m + "§r" + ("9,999만" if re.search("gold|nstar", b[1] or "") else "999" if "enh_" in (b[1] or "") or "[RPG:F]" in f["title"] else "9999/9999" if "/" in body else "9999")
        elif "[HI]" in m: b[0] = m + "§r99"; b[1] = b[1] or "textures/items/diamond"
        elif "[VOID]" in m or "[VP]" in m: pass
        elif "[HN]" in m: b[0] = m + "§rAdventurer12345"
        elif "[HL]" in m: b[0] = m + "§r100"
        elif "[HX]" in m: b[0] = m + "§r99.9만/568만"
        elif "[HS" in m: b[0] = re.sub(r"\n.*", "\n999.9만", b[0])
        elif "[HW]" in m: b[0] = m + "§r999.9만"
        elif "[HJ]" in m: b[0] = m + "§r현상금 사냥꾼"
        elif "[S]" in m: b[0] = m.replace("[SM]", "") + "[SM]§r전설의 고대 용의 심장이 담긴 대검 +15"
        elif "[HUB]" in f["title"] and "[I]" in m: pass
        elif "[I]" in m and "[RPG:G]" in f["title"]: b[0] = m + "§r9999G"
        elif "[I]" in m and "[RPG:J]" in f["title"]: b[0] = m + "§r현상금 사냥꾼"
        elif "[I]" in m and "[RPG:D]" not in f["title"]: b[0] = m + "§r왕도 남서 골목에 숨은 오래된 비밀 통로" + ("\n아직 받지 않음 · 레벨 100부터 · 왕도 초원".split(" · ")[0] if "\n" in body else ""); n += 1
        elif "[W3]" in m: b[0] += "\n" + "아주 긴 설명이 계속 이어지며 여러 줄로 나뉜다. " * 8
    if not home:
        k = next((i for i, b in enumerate(f["buttons"]) if b[0].startswith("[I]")), None)
        if k is not None and "[RPG:D]" not in f["title"]:
            proto = [b for b in f["buttons"] if b[0].startswith("[I]")]
            while len([b for b in f["buttons"] if b[0].startswith("[I]")]) < (15 if "[RPG:J]" in f["title"] else 30): f["buttons"].insert(k, [proto[-1][0].replace("[ON]", ""), proto[-1][1]])
    f["body"] = (f["body"] or "") + ("\n이야기가 길게 이어진다. 모험가여, 부디 들어 주게나." * 14 if "[RPG:D]" in f["title"] else ""); return f
def look(a):
    rp, f, size = a; W, H = map(int, size.split("x")); v = View(PACK, f, (W, H)); bad = []
    root = v.make("root@rpg_form.router", {}, dict(v.p.glob), {}, None, "rpg_form"); ix, iy = 10.5, 2.2; root.w, root.h = W - 2 * ix, H - 2 * iy; out = []; v.place(root, ix, iy, root.w, root.h, 0, (0, 0, W, H), 1, out)
    up = {}
    def walk(n, inside): 
        up[id(n)] = inside
        for k in n.kids: walk(k, inside or getattr(n, "scroll", False))
    walk(root, False); say = lambda n: "".join(q[0] for l in n.L for q in l)[:30]; seen = {}; labels = []; pics = []
    for layer, _, n, c, alpha in out:
        if n.type not in ("label", "image", "custom") or alpha == 0: continue
        x0, y0, x1, y1 = n.x, n.y, n.x + n.w, n.y + (n.need if n.type == "label" else n.h); s = up[id(n)]
        if n.type == "label":
            t = say(n)
            if not t.strip(): continue
            w = max(sum(v.adv(q[0], q[2]) for q in l) for l in n.L) * v.text(n)[2]; al = {"left": 0, "right": 1}.get(n.V("text_alignment", "left"), .5); x0 = n.x + (n.w - w) * al; x1 = x0 + w
            if n.need > n.h + 1.5 and not isinstance(n.V("size")[1], str): bad.append(f"cut by its own height: {t!r} {n.need:.0f}>{n.h:.0f}")
            if w > n.w + 1.5: bad.append(f"wider than its place: {t!r} {w:.0f}>{n.w:.0f}")
            if re.search(r"\[[A-Z]+\d?\]", t): bad.append(f"a mark is to be read: {t!r}")
            if n.V("max_size") and n.need > v.dim(n.V("max_size")[1], 1, n.w, 999, n) + 1.5 and n.V("max_size")[1] != "default": bad.append(f"cut by max: {t!r} {n.need:.0f}")
        elif n.type == "image" and not (n.V("texture", "") if not str(n.V("texture", "")).startswith("#") else "") and not n.env.get("#texture"): continue
        inx = x0 >= c[0] - 1.5 and x1 <= c[2] + 1.5; iny = y0 >= c[1] - 1.5 and y1 <= c[3] + 1.5; own = n.type == "label" or (n.type == "image" and not n.V("texture"))
        if own and (not inx or not (iny or s)): bad.append(f"cut at an edge: {n.name} {(say(n) if n.type == 'label' else n.env.get('#texture', ''))!r} x {x0:.0f}-{x1:.0f} y {y0:.0f}-{y1:.0f} in {[round(q) for q in c]}")
        if n.idx is not None and own: seen[n.idx] = seen.get(n.idx, 0) + 1
        r = (max(x0, c[0]), max(y0, c[1]), min(x1, c[2]), min(y1, c[3]))
        if own and r[2] > r[0] and r[3] > r[1]: labels.append((r, n, layer, s))
    for i, (a_, n, la, sa) in enumerate(labels):
        for b_, m, lb, sb in labels[i + 1:]:
            if n.type != "label" and m.type != "label": continue
            if (sa and lb > 22 and la < 22) or (sb and la > 22 and lb < 22): continue      # (words drawn up and down behind the sheet of buttons, which covers them)
            if n.idx == m.idx and n.idx is not None and (n.type != "label" or m.type != "label") and "count" in (n.name, m.name): continue      # (a count stands on its picture)
            ox = min(a_[2], b_[2]) - max(a_[0], b_[0]); oy = min(a_[3], b_[3]) - max(a_[1], b_[1])
            if ox > 1.5 and oy > 2.0: bad.append(f"over each other: {say(n) if n.type == 'label' else 'pic'!r} / {say(m) if m.type == 'label' else 'pic'!r} by {ox:.0f}x{oy:.0f}")
    for i, (t, p) in enumerate(f["buttons"]):
        words = re.sub(r"\[[A-Z]+\d?\]|§.", "", t).strip()
        if not str(t).startswith("[-]") and (words or p) and i not in seen: bad.append(f"not on the screen: {t[:40]!r}")
    return f["name"], size, bad + [w for w in v.warn if "no texture" not in w]
if __name__ == "__main__":
    PACK = Pack(sys.argv[1]); F = json.load(open(sys.argv[2])); F += [stuffed(f) for f in F]; sizes = sys.argv[3:] or SIZES; R = {}
    with Pool(4) as p:
        for n, s, b in p.imap_unordered(look, [(None, f, s) for f in F for s in sizes], 4):
            for w in dict.fromkeys(b): R.setdefault(w, []).append(f"{n}@{s}")
    for w, at in sorted(R.items(), key=lambda k: -len(k[1]))[:int(os.environ.get("TOP", 60))]: print(len(at), w, "|", " ".join(at[:3]))
    print(f"{len(F)} windows x {len(sizes)} sizes: {sum(map(len, R.values()))} faults"); sys.exit(bool(R))
