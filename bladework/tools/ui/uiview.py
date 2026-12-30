"""Draws a server form (ActionFormData) the way the packs' JSON UI lays it out, without the game - to look at, not to the pixel.
  python3 uiview.py <resource pack> <forms.json> <out dir> [WxH]      forms.json: [{name, title, body, buttons: [[text, icon], ...]}, ...]
Known differences: the font is Unifont at half size (the game's own Hangul comes from it), the live player is a grey figure, buttons are at rest."""
import copy, json, os, re, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
UNI = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
COL = dict(zip("0123456789abcdefgmnpqstu", [(0,0,0),(0,0,170),(0,170,0),(0,170,170),(170,0,0),(170,0,170),(255,170,0),(198,198,198),(85,85,85),(85,85,255),(85,255,85),(85,255,255),(255,85,85),(255,85,255),(255,255,85),(255,255,255),(221,214,5),(151,22,7),(180,104,77),(222,177,45),(71,160,54),(44,186,168),(33,73,123),(154,92,198)]))
def load(f):
    s = open(f, encoding="utf-8-sig").read()
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", s))

class Expr:                                   # the arithmetic of "source_property_name"
    T = re.compile(r"\s*('(?:[^'])*'|[()=<>+*/-]|and\b|or\b|not\b|#[\w.]+|\$[\w.]+|[\d.]+|true\b|false\b)")
    def __init__(s, src, env): s.t = s.T.findall(src); s.i = 0; s.e = env
    def pk(s): return s.t[s.i] if s.i < len(s.t) else None
    def nx(s): s.i += 1; return s.t[s.i - 1]
    def run(s): return s.or_()
    def or_(s):
        v = s.and_()
        while s.pk() == "or": s.nx(); w = s.and_(); v = bool(v) or bool(w)
        return v
    def and_(s):
        v = s.cmp()
        while s.pk() == "and": s.nx(); w = s.cmp(); v = bool(v) and bool(w)
        return v
    def cmp(s):
        v = s.add()
        while s.pk() in ("=", "<", ">"): o = s.nx(); w = s.add(); v = v == w if o == "=" else v < w if o == "<" else v > w
        return v
    def add(s):
        v = s.mul()
        while s.pk() in ("+", "-"):
            o = s.nx(); w = s.mul()
            if o == "+": v = str(v) + str(w) if isinstance(v, str) or isinstance(w, str) else v + w
            else: v = v.replace(str(w), "") if isinstance(v, str) else v - w
        return v
    def mul(s):
        v = s.un()
        while s.pk() in ("*", "/"):
            o = s.nx(); w = s.un()
            if isinstance(v, str) and v.startswith("%."): v = str(w).encode()[:int(re.findall(r"\d+", v)[0])].decode(errors="ignore")
            else: v, w = (float(q or 0) if isinstance(q, str) else q for q in (v, w)); v = v * w if o == "*" else v / w
        return v
    def un(s):
        t = s.nx()
        if t == "not": return not s.un()
        if t == "(": v = s.or_(); s.nx(); return v
        if t[0] == "'": return t[1:-1]
        if t in ("true", "false"): return t == "true"
        if t[0] in "#$": return s.e.get(t, "")
        return float(t) if "." in t else int(t)

class Pack:
    def __init__(s, root):
        s.root = root; s.more = os.environ.get("VANILLA"); s.ns = {}
        for f in load(os.path.join(root, "ui/_ui_defs.json"))["ui_defs"] + ["ui/server_form.json"]:
            d = load(os.path.join(root, f)); n = d.pop("namespace"); s.ns.setdefault(n, {}).update({k.split("@")[0]: (k.split("@")[1] if "@" in k else None, v) for k, v in d.items() if isinstance(v, dict)})
        g = os.path.join(root, "ui/_global_variables.json"); s.glob = load(g) if os.path.exists(g) else {}
        s.ns["common"] = {"button": (None, {"type": "button", "size": ["100%", "100%"]}), "scrolling_panel": (None, {"type": "scroller", "size": ["100%", "100%"]}), "empty_panel": (None, {"type": "panel"})}
    @lru_cache(None)
    def base(s, ref):
        n, k = ref.split("."); 
        if n not in s.ns or k not in s.ns[n]: return {}
        b, v = s.ns[n][k]; out = dict(s.base(b)) if b else {}; out.update({**v, "__ns": n}); return out
    @lru_cache(None)
    def tex(s, name):
        for e in (".png", ".tga", ""):
            p = os.path.join(s.root, name + e)
            if not os.path.isfile(p) and s.more: p = os.path.join(s.more, name + e)
            if os.path.isfile(p):
                j = os.path.join(s.root, name + ".json"); m = load(j) if os.path.exists(j) else {}
                return Image.open(p).convert("RGBA"), m
        return None
    @lru_cache(None)
    def glyphs(s, page): 
        p = os.path.join(s.root, f"font/glyph_{page:02X}.png"); return Image.open(p).convert("RGBA") if os.path.exists(p) else None

class Node: pass
class View:
    def __init__(s, pack, form, size, zoom=3):
        s.p = pack; s.f = form; s.W, s.H = size; s.z = zoom; s.warn = []; s.font = ImageFont.truetype(UNI, 16)
    # -- text
    def runs(s, t, color):
        out, c, b = [], tuple(color), False; i = 0
        while i < len(t):
            if t[i] == "§" and i + 1 < len(t):
                k = t[i + 1].lower(); i += 2
                if k in COL: c = COL[k]
                elif k == "l": b = True
                elif k == "r": c, b = tuple(color), False
                continue
            out.append((t[i], c, b)); i += 1
        return out
    def adv(s, ch, b):
        o = ord(ch)
        if 0xE000 <= o <= 0xF8FF: return 9
        w = 8 if (o >= 0x1100) else 6 if o > 127 else {" ": 4, "i": 2, "l": 3, ".": 2, ",": 2, "!": 2, ":": 2, "|": 2, "'": 2, "t": 4, "I": 4, "[": 4, "]": 4, "(": 5, ")": 5, "f": 5, "k": 5}.get(ch, 6)
        return w + (1 if b else 0)
    def lines(s, t, color, width, scale):
        L, cur, w = [], [], 0; lim = None if width is None else width / scale + .01
        def flush():
            nonlocal cur, w; L.append(cur); cur, w = [], 0
        for r in s.runs(t, color):
            if r[0] == "\n": flush(); continue
            a = s.adv(r[0], r[2])
            if lim is not None and w + a > lim and cur:
                sp = max((i for i, q in enumerate(cur) if q[0] == " "), default=-1)
                if r[0] == " ": flush(); continue
                rest = cur[sp + 1:] if sp > 0 else []
                if sp > 0: cur = cur[:sp]
                flush(); cur = rest; w = sum(s.adv(q[0], q[2]) for q in rest)
            cur.append(r); w += a
        flush(); return L
    # -- building the tree
    def make(s, key, spec, vars_, env, idx, parent_ns):
        name, _, ref = key.partition("@"); vars_ = dict(vars_)
        if ref.startswith("$"): ref = vars_.get(ref, "")
        if ref and "." not in ref: ref = parent_ns + "." + ref
        if ref and ref.split(".")[0] not in s.p.ns: s.warn.append("unknown " + ref)
        d = {**(s.p.base(ref) if ref else {}), **spec}; ns = d.get("__ns", parent_ns)
        for k, v in d.items():
            if k.startswith("$") and k.endswith("|default"): vars_.setdefault(k[:-8], v)
        for k, v in d.items():
            if k.startswith("$") and not k.endswith("|default"): vars_[k] = vars_.get(v, v) if isinstance(v, str) and v.startswith("$") else v
        def V(k, dv=None):
            v = d.get(k, dv); n = 0
            while isinstance(v, str) and v.startswith("$") and re.fullmatch(r"\$[\w.]+", v) and n < 9: v = vars_.get(v, dv); n += 1
            return v
        n = Node(); n.name = name; n.d = d; n.V = V; n.type = V("type", "panel"); n.kids = []; n.env = env = dict(env); n.idx = idx
        if V("ignored") is True: return None
        n.vis = V("visible", True); n.vis = n.vis not in (False, "false")
        def bind(bl):
            for b in bl or []:
                t = b.get("binding_type", "global"); nm = b.get("binding_name"); nm = vars_.get(nm, nm); ov = b.get("binding_name_override", nm); val = None
                if t == "view":
                    try: val = Expr(re.sub(r"\$[\w.]+", lambda m: m[0], b["source_property_name"]), {**vars_, **env}).run()
                    except Exception as e: s.warn.append(f"{name}: {e} in {b['source_property_name'][:80]}"); continue
                    ov = b["target_property_name"]
                elif t == "collection_details": continue
                elif nm == "#title_text": val = s.f["title"]
                elif nm == "#form_text": val = s.f["body"]
                elif nm == "#form_button_contents": val = len(s.f["buttons"])
                elif idx is not None and nm in ("#form_button_text", "#form_button_texture", "#form_button_texture_file_system"):
                    b_ = s.f["buttons"][idx] if idx < len(s.f["buttons"]) else None
                    val = "" if b_ is None else b_[0] if nm == "#form_button_text" else (b_[1] or "") if nm == "#form_button_texture" else "InUserPackage"
                else: continue
                env[ov] = val
                if ov == "#visible": n.vis = bool(val) and val != "false"
        bind(d.get("bindings"))
        if idx is not None and idx >= len(s.f["buttons"]): n.vis = False
        if not n.vis: return n
        t = n.type; add = lambda k, sp, i=idx: n.kids.append(s.make(k, sp, vars_, env, i, ns))
        if t == "scroller":
            pane = {"type": "panel", "clips_children": True, "anchor_from": "top_left", "anchor_to": "top_left", "size": V("$scrolling_pane_size", ["100%", "100%"]), "offset": V("$scrolling_pane_offset", [0, 0]), "controls": [{"content@" + vars_["$scrolling_content"]: {"anchor_from": "top_left", "anchor_to": "top_left"}}]}
            n.type = "panel"; n.scroll = True; add("pane", pane)
        elif t == "grid":
            c, r = V("grid_dimensions", [1, 1]); n.dim = (c, r)
            if V("grid_item_template"):
              for i in range(c * r): n.kids.append(s.make("cell@" + V("grid_item_template"), {}, vars_, env, i, ns))
        elif d.get("factory"):
            fc = d["factory"]; ref = (fc.get("control_ids") or {}).get("button") or fc.get("control_name")
            for i in range(len(s.f["buttons"])): n.kids.append(s.make("b" + ref, {}, vars_, env, i, ns))
        for c in V("controls", []) or []:
            for k, sp in c.items():
                nm = k.split("@")[0]
                if t == "button" and nm in ("hover", "pressed", "locked"): 
                    if s.f.get("state") != nm: continue
                if "collection_index" in sp: add(k, sp, sp["collection_index"]); continue
                if t == "grid" and "grid_position" in sp: add(k, sp, sp["grid_position"][1] * n.dim[0] + sp["grid_position"][0]); n.kids[-1].at = n.kids[-1].idx; continue
                add(k, sp)
        n.kids = [k for k in n.kids if k is not None]; n.kids.sort(key=lambda k: 0)
        return n
    # -- sizes
    def text(s, n):
        t = n.V("text", ""); t = str(n.env.get(t, s.f["body"] if t == "#form_text" else "")) if t.startswith("#") else t; c = n.V("color", [1, 1, 1]) or [1, 1, 1]
        c = {"white": [1,1,1], "black": [0,0,0]}.get(c, [1,1,1]) if isinstance(c, str) else c
        sc = n.V("font_scale_factor", 1) * {"small": .5, "normal": 1, "large": 2, "extra_large": 4}.get(n.V("font_size", "normal"), 1)
        return t, tuple(int(v * 255) for v in c[:3]), sc
    def dim(s, v, axis, pw, ph, n, other=None):
        if isinstance(v, (int, float)): return v
        tot = 0; v = str(v).replace("px", "")
        for sg, num, u in re.findall(r"([+-]?)\s*([\d.]+)\s*(%cm|%sm|%c|%x|%y|%)?", v):
            x = float(num); P = pw if axis == 0 else ph
            x = x if not u else x / 100 * (s.content(n, axis, pw, ph, other) if u in ("%c", "%cm", "%sm") else (other or 0) if u in ("%x", "%y") else P)
            tot += -x if sg == "-" else x
        return tot
    def measure(s, n, pw, ph):
        sz = n.V("size"); 
        if sz is None: sz = ["default", "default"] if n.type in ("label",) else ["100%", "100%"] if n.type != "stack_panel" else (["100%", "100%c"] if n.V("orientation", "vertical") == "vertical" else ["100%c", "100%"])
        if not isinstance(sz, list): sz = [sz, sz]
        if n.type == "label":
            t, c, sc = s.text(n); W = None if sz[0] == "default" else s.dim(sz[0], 0, pw, ph, n)
            mx = n.V("max_size"); mw = s.dim(mx[0], 0, pw, ph, n) if mx and mx[0] != "default" else None
            L = s.lines(t, c, W if W is not None else mw if mw is not None else pw if pw > 0 else None, sc); n.L = L
            w = W if W is not None else max((sum(s.adv(q[0], q[2]) for q in l) for l in L), default=0) * sc
            n.need = len(L) * 10 * sc; h = n.need if sz[1] == "default" else s.dim(sz[1], 1, pw, ph, n); n.w, n.h = w, h; return w, h
        fw = sz[0] in ("fill", "default"); fh = sz[1] in ("fill", "default")
        hy = s.dim(sz[1], 1, pw, ph, n) if '%y' in str(sz[0]) and not fh else ph; w = pw if fw else s.dim(sz[0], 0, pw, ph, n, hy); h = ph if fh else s.dim(sz[1], 1, pw, ph, n, w)
        for k, f in (("max_size", min), ("min_size", max)):
            m = n.V(k)
            if m:
                if m[0] != "default": w = f(w, s.dim(m[0], 0, pw, ph, n))
                if m[1] != "default": h = f(h, s.dim(m[1], 1, pw, ph, n, w))
        n.w, n.h = w, h; return w, h
    def content(s, n, axis, pw, ph, other):
        ks = [k for k in n.kids if k.vis]; bw = other if (axis == 1 and other) else pw
        if axis == 1:
            sz = n.V("size"); 
            if other is None and isinstance(sz, list): bw = pw if "c" in str(sz[0]) else s.dim(sz[0], 0, pw, ph, n)
        v = [s.measure(k, bw, 0 if axis else ph)[axis] for k in ks]; along = n.type == "stack_panel" and (n.V("orientation", "vertical") == "vertical") == (axis == 1)
        return (sum(v) if along else max(v, default=0))
    # -- placing and drawing
    A = {"top": (.5, 0), "bottom": (.5, 1), "left": (0, .5), "right": (1, .5), "center": (.5, .5), "top_left": (0, 0), "top_right": (1, 0), "bottom_left": (0, 1), "bottom_right": (1, 1), "top_middle": (.5, 0), "bottom_middle": (.5, 1), "left_middle": (0, .5), "right_middle": (1, .5)}
    def place(s, n, x, y, w, h, layer, clip, alpha, out):
        if not n.vis: return
        n.x, n.y = x, y; layer = layer + (n.V("layer", 0) or 0); a = n.V("alpha", 1); alpha = alpha * (a if isinstance(a, (int, float)) else 1)
        out.append((layer, len(out), n, clip, alpha))
        if n.V("clips_children"): clip = (max(clip[0], x), max(clip[1], y), min(clip[2], x + w), min(clip[3], y + h))
        ks = [k for k in n.kids if k.vis]
        if n.type == "stack_panel":
            vert = n.V("orientation", "vertical") == "vertical"; ms = [s.measure(k, w, h) for k in ks]
            fill = [i for i, k in enumerate(ks) if isinstance(k.V("size"), list) and k.V("size")[1 if vert else 0] == "fill"]; left = (h if vert else w) - sum(m[1 if vert else 0] for i, m in enumerate(ms) if i not in fill); c = 0
            for i, k in enumerate(ks):
                kw, kh = ms[i]; L = left / len(fill) if fill else 0
                if i in fill: kw, kh = (kw, L) if vert else (L, kh); k.w, k.h = kw, kh
                fr = s.A[k.V("anchor_from", "center" )]; o = s.off(k, w, h); kx = x + (w - kw) * fr[0] if vert else x + c; ky = y + c if vert else y + (h - kh) * fr[1]
                s.place(k, kx + o[0], ky + o[1], kw, kh, layer, clip, alpha, out); c += kh if vert else kw
            if c > (h if vert else w) + .6: s.warn.append(f"stack '{n.name}' is {c:.0f} long in {(h if vert else w):.0f}")
            return
        if n.type == "grid":
            cw, ch = w / n.dim[0], h / n.dim[1]
            for i, k in enumerate(n.kids):
                i = getattr(k, "at", i)
                if k.vis:
                    kw, kh = s.measure(k, cw, ch); s.place(k, x + (i % n.dim[0]) * cw + (cw - kw) / 2, y + (i // n.dim[0]) * ch + (ch - kh) / 2, kw, kh, layer, clip, alpha, out)
            return
        for k in ks:
            kw, kh = s.measure(k, w, h); fr = s.A[k.V("anchor_from", "center")]; to = s.A[k.V("anchor_to", "center")]; o = s.off(k, w, h)
            s.place(k, x + w * fr[0] - kw * to[0] + o[0], y + h * fr[1] - kh * to[1] + o[1], kw, kh, layer, clip, alpha, out)
    def off(s, n, w, h):
        o = n.V("offset", [0, 0]) or [0, 0]; x, y = s.dim(o[0], 0, w, h, n), s.dim(o[1], 1, w, h, n)
        if n.V("use_anchored_offset"): x += float(n.env.get("#anchored_offset_value_x", 0) or 0) * w; y += float(n.env.get("#anchored_offset_value_y", 0) or 0) * h      # (a share of what it stands in)
        return x, y
    def nine(s, im, meta, w, h):
        z = s.z; ns = meta.get("nineslice_size"); W, H = max(1, round(w * z)), max(1, round(h * z))
        if not ns: return im.resize((W, H), Image.NEAREST)
        l, t, r, b = ns if isinstance(ns, list) else [ns] * 4; bs = meta.get("base_size", im.size); k = im.width / bs[0]; o = Image.new("RGBA", (W, H))
        sx = [0, l, bs[0] - r, bs[0]]; sy = [0, t, bs[1] - b, bs[1]]; dx = [0, l * z, W - r * z, W]; dy = [0, t * z, H - b * z, H]
        for i in range(3):
            for j in range(3):
                bw, bh = round(dx[i + 1] - dx[i]), round(dy[j + 1] - dy[j])
                if bw > 0 and bh > 0 and sx[i + 1] > sx[i] and sy[j + 1] > sy[j]: o.paste(im.crop((int(sx[i] * k), int(sy[j] * k), int(sx[i + 1] * k), int(sy[j + 1] * k))).resize((bw, bh), Image.NEAREST), (round(dx[i]), round(dy[j])))
        return o
    def draw(s, bg):
        root = s.make("root@rpg_form.router", {}, dict(s.p.glob), {}, None, "rpg_form"); out = []; root.w, root.h = s.W, s.H
        ix, iy = map(float, os.environ.get("INSET", "10.5,2.2").split(","))      # (a tablet or a telephone sets the window in from its edges: measured on an iPad)
        root.w, root.h = s.W - 2 * ix, s.H - 2 * iy; s.place(root, ix, iy, root.w, root.h, 0, (0, 0, s.W, s.H), 1, out); z = s.z; C = bg.resize((s.W * z, s.H * z)).convert("RGBA"); s.boxes = []
        for layer, _, n, clip, alpha in sorted(out, key=lambda o: (o[0], o[1])):
            im = None
            if n.w <= 0 or n.h <= 0 or clip[2] <= clip[0] or clip[3] <= clip[1]: continue
            if n.type == "image":
                t = n.V("texture", ""); t = n.env.get("#texture", "") if not t or str(t).startswith("#") else t
                if not t: continue
                g = s.p.tex(t)
                if not g: 
                    if not t.startswith("textures/ui/White"): s.warn.append("no texture " + t); continue
                    g = (Image.new("RGBA", (1, 1), (255, 255, 255, 255)), {})
                uv = n.V("uv"); src = g[0]
                if uv: us = n.V("uv_size"); src = src.crop((uv[0], uv[1], uv[0] + us[0], uv[1] + us[1]))
                if not g[1].get("nineslice_size") and n.V("keep_ratio", True) and not n.V("fill") and src.height and src.width:      # (as the game does: a picture keeps its proportions unless told not to)
                    k = min(n.w / src.width, n.h / src.height); w0, h0 = src.width * k, src.height * k; n.x += (n.w - w0) / 2; n.y += (n.h - h0) / 2; n.w, n.h = w0, h0
                im = s.nine(src, g[1], n.w, n.h); c = n.V("color")
                cr = n.V("clip_ratio")
                if isinstance(c, list): r, gg, b, a = im.split(); im = Image.merge("RGBA", [q.point(lambda v, m=m: int(v * m)) for q, m in zip((r, gg, b), c)] + [a])
            elif n.type == "custom":
                im = Image.new("RGBA", (max(1, round(n.w * z)), max(1, round(n.h * z)))); d = ImageDraw.Draw(im); w, h = im.size
                for q in ((.36, .1, .64, .3), (.36, .31, .64, .64), (.22, .31, .35, .62), (.65, .31, .78, .62), (.36, .65, .49, .97), (.51, .65, .64, .97)): d.rectangle([q[0] * w, q[1] * h, q[2] * w, q[3] * h], fill=(150, 150, 160, 255))
            elif n.type == "label": im = s.label(n)
            if im is None: continue
            if n.type == "label" and n.need > n.h + 6 or n.type == "label" and n.y + n.need > clip[3] + 2 and False: s.warn.append(f"text runs over: {''.join(q[0] for l in n.L for q in l)[:40]!r} needs {n.need:.0f} has {n.h:.0f}")
            if alpha < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
            L = Image.new("RGBA", C.size); L.paste(im, (round(n.x * z), round(n.y * z))); box = [round(v * z) for v in clip]; part = L.crop(box); base = C.crop(box); C.paste(Image.alpha_composite(base, part), box[:2])
        return C
    def label(s, n):
        _, _, sc = s.text(n); z = s.z; pad = 2; al = {"left": 0, "right": 1}.get(n.V("text_alignment", "left"), .5); im = Image.new("RGBA", (max(1, round((n.w + pad) * z)), max(1, round((max(n.h, n.need) + pad) * z))))
        sh = n.V("shadow", False) in (True, "true"); k = sc * z / 2; y = 0
        for l in n.L:
            w = sum(s.adv(q[0], q[2]) for q in l) * sc; x = (n.w - w) * al
            for ch, c, b in l:
                o = ord(ch)
                if 0xE000 <= o <= 0xF8FF:
                    g = s.p.glyphs(o >> 8)
                    if g: q = g.width // 16; r, cc = (o & 255) >> 4, o & 15; gi = g.crop((cc * q, r * q, cc * q + q, r * q + q)).resize((max(1, round(8 * sc * z)),) * 2, Image.LANCZOS); im.alpha_composite(gi, (max(0, round(x * z)), max(0, round((y + sc) * z))))
                elif ch != " ":
                    m = Image.new("L", (18, 18)); ImageDraw.Draw(m).text((0, 0), ch, fill=255, font=s.font); bb = m.getbbox()
                    if bb:
                        aw = (s.adv(ch, False) - 1) * 2; hang = o >= 0x1100; gl = m.crop((0 if hang else bb[0], 0, 16 if hang else bb[2], 17)); gw = 16 if hang else min(gl.width, max(2, aw)); gl = gl.resize((max(1, round(gw * k)), max(1, round(17 * k))), Image.BILINEAR if k < 1.5 else Image.NEAREST)
                        for dx, dy, col in (((1, 1, tuple(v // 4 for v in c)),) if sh else ()) + (((.5, 0, c),) if b else ()) + ((0, 0, c),):
                            px = Image.new("RGBA", gl.size, col + (0,)); px.putalpha(gl); im.alpha_composite(px, (max(0, round((x + dx * sc) * z)), max(0, round((y + dy * sc) * z))))
                x += s.adv(ch, b) * sc
            y += 10 * sc
        return im
def scene(w, h):
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for y in range(h): t = y / h; d.line([(0, y), (w, y)], fill=(int(120 + 60 * t), int(165 + 30 * t), int(220 - 20 * t)) if t < .5 else (int(80 - 20 * t), int(125 - 30 * t), 60))
    return im
if __name__ == "__main__":
    pack = Pack(sys.argv[1]); os.makedirs(sys.argv[3], exist_ok=True); W, H = map(int, (sys.argv[4] if len(sys.argv) > 4 else "455x341").split("x")); only = sys.argv[5] if len(sys.argv) > 5 else ""
    for f in json.load(open(sys.argv[2])):
        if only and only not in f["name"]: continue
        v = View(pack, f, (W, H)); v.draw(scene(W, H)).convert("RGB").save(os.path.join(sys.argv[3], f["name"] + ".png")); print(f["name"], "|", f["title"][:40], "|", len(f["buttons"]), "buttons", *("\n    " + w for w in dict.fromkeys(v.warn)))
