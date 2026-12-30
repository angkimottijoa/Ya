"""The small map as it stands on the screen: python3 mapshot.py <rp> <shots.json of mapshot.mjs> <out.png>  (its letters are drawn by their own widths: one page of the font is one width)"""
import json, sys
from PIL import Image, ImageDraw
from uiview import Pack, View, Node
CW, CH = 8.41, 7.85
wide = lambda c: {0xF3: 2, 0xF4: 3, 0xF5: 4, 0xF6: 5, 0xF7: 6, 0xF8: 8}.get(ord(c) >> 8, 1)
class Map(View):
    def measure(s, n, pw, ph):
        if n.type != "label": return super().measure(n, pw, ph)
        t = str(n.env.get("#text", "")); n.rows = t.split("\n"); n.need = 0; sc = n.V("font_scale_factor", 1); n.w, n.h = max(sum(map(wide, r)) for r in n.rows) * CW * sc, len(n.rows) * CH * sc; return n.w, n.h
    def label(s, n):
        sc = n.V("font_scale_factor", 1); z = s.z; rows = n.rows; W, H = n.w, n.h
        im = Image.new("RGBA", (max(1, round(W * z)), max(1, round(H * z)))); n.x += (n.w - W) / 2; n.y += (n.h - H) / 2; n.w, n.h = W, H
        for j, r in enumerate(rows):
            x = 0
            for c in r:
                o = ord(c); k = wide(c); g = s.p.glyphs(o >> 8) if o > 255 else None
                if g: q = g.width // 16; r_, cc = (o & 255) >> 4, o & 15; d = g.crop((cc * q, r_ * q, cc * q + q, r_ * q + q)).resize((max(1, round(k * CW * sc * z + .4)), max(1, round(k * CW * sc * z + .4)))); im.alpha_composite(d, (min(im.width - 1, round(x * CW * sc * z)), max(0, round((j - (k - 1) / 2) * CH * sc * z))))
                x += k
        return im
if __name__ == "__main__":
    pack = Pack(sys.argv[1]); shots = json.load(open(sys.argv[2])); out = []; z = 5
    for sh in shots:
        v = Map(pack, {"title": "", "body": "", "buttons": [], "name": sh["name"]}, (90, 84), z)
        root = v.make("w@mm::map.widget", {"offset": [0, 0]}, dict(pack.glob), {"#mm_text": sh["title"]}, None, "mm::map"); import os; os.environ["INSET"] = "0,0"; made = v.make; v.make = lambda *a: root
        root.vis = True; im = v.draw(Image.new("RGB", (90, 84), (120, 150, 110))); out.append(im.convert("RGB")); print(sh["name"], *dict.fromkeys(v.warn))
    W = sum(i.width for i in out[:3]); o = Image.new("RGB", (W, out[0].height * ((len(out) + 2) // 3)))
    for k, i in enumerate(out): o.paste(i, (k % 3 * i.width, k // 3 * i.height))
    o.save(sys.argv[3])
