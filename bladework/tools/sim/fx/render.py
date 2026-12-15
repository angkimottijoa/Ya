# Render evaluated particle points (from evalpts.mjs) as an orthographic image. Usage: render.py out.png W H yaw pitch [only_regex] file...
import json, sys, math, re, os
from PIL import Image, ImageDraw, ImageFont
RP = os.environ["RP"]
out, W, H, yaw, pitch = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
only = re.compile(sys.argv[6]) if sys.argv[6] != "-" else None
files = sys.argv[7:]
texc, colc = {}, {}
def tex(t):
    if t not in texc:
        p = os.path.join(RP, t + ".png")
        texc[t] = Image.open(p).convert("RGBA") if os.path.exists(p) else None
    return texc[t]
def sample(t, uv):
    k = (t, tuple(uv))
    if k in colc: return colc[k]
    im = tex(t); r = None
    if im is not None:
        W0, H0 = im.size
        x0, y0 = int(uv[0] * W0), int(uv[1] * H0); x1, y1 = max(x0 + 1, int((uv[0] + uv[2]) * W0)), max(y0 + 1, int((uv[1] + uv[3]) * H0))
        x0, y0, x1, y1 = max(0, min(W0 - 1, x0)), max(0, min(H0 - 1, y0)), max(1, min(W0, x1)), max(1, min(H0, y1))
        cr = im.crop((x0, y0, x1, y1)); px = list(cr.getdata()); op = [p for p in px if p[3] > 40]
        if not op: r = (0, 0, 0, 0)
        else: n = len(op); r = (sum(p[0] for p in op) / n / 255, sum(p[1] for p in op) / n / 255, sum(p[2] for p in op) / n / 255, len(op) / len(px))
    colc[k] = r; return r
cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
P = []
for f in files:
    for x, y, z, s, col, t, uv, pid in json.load(open(f)):
        if only and not only.search(pid): continue
        r, g, b, a = (col + [1, 1, 1, 1])[:4]
        if t and uv:
            sc = sample(t, uv)
            if sc is not None:
                if sc[3] < 0.15: continue
                r, g, b = r * sc[0], g * sc[1], b * sc[2]
        X = x * cy + z * sy; Zd = -x * sy + z * cy
        Y = y * cp - Zd * sp; D = y * sp + Zd * cp
        P.append((D, X, Y, s, (r, g, b, a)))
if not P: print("no points"); sys.exit()
xs = sorted(p[1] for p in P); ys = sorted(p[2] for p in P)
q = lambda a, f: a[min(len(a) - 1, int(f * len(a)))]
x0, x1, y0, y1 = q(xs, .005), q(xs, .995), q(ys, .005), q(ys, .995)
span = max(x1 - x0, (y1 - y0) * W / H, 1) * 1.08; cx, cy2 = (x0 + x1) / 2, (y0 + y1) / 2; k = W / span
img = Image.new("RGB", (W, H), (14, 16, 22)); d = ImageDraw.Draw(img, "RGBA")
for D, X, Y, s, (r, g, b, a) in sorted(P, key=lambda p: p[0]):
    u, v = W / 2 + (X - cx) * k, H / 2 - (Y - cy2) * k; h = max(0.6, s * k * 0.5)
    d.rectangle([u - h, v - h, u + h, v + h], fill=(int(min(1, r) * 255), int(min(1, g) * 255), int(min(1, b) * 255), int(max(0.25, min(1, a)) * 255)))
lab = os.path.basename(out)
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
except Exception: font = None
d.text((6, 4), f"{len(P)} pts  {span:.1f}m wide", fill=(200, 200, 200), font=font)
img.save(out); print(out, len(P))
