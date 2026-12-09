import sys, math
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]
W, H = 1500, 1180
img = Image.new("RGB", (W, H), (30, 32, 40)); d = ImageDraw.Draw(img)
try: F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15); FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18); FS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
except Exception: F = FB = FS = ImageFont.load_default()
# ---------------- impact tiers: one timeline each, tick 0 = the hit
d.text((20, 14), "Impact tiers (tick 0 = hit lands; 1 tick = 1/20 s)", font=FB, fill=(255, 230, 120))
TIERS = [("L1  opening hits", 2, 2, 0.04, 0.08, None, 0, "hit, high pitch"),
         ("L2  late hits, dash, air", 4, 2, 0.12, 0.15, None, 0, "hit low + thud"),
         ("L3  opened back / partial ignition", 5, 3, 0.25, 0.20, "orbit_near 4 ticks (view stays free)", 4, "hit low + thud + clash"),
         ("L4  five seeds ignite", 10, 0, 0.60, 0.35, "free camera, locked 11 ticks", 7, "clash + fire blast at +4")]
x0, tw = 330, 44
for i in range(-10, 19):
    x = x0 + (i + 10) * tw / 1.6
ROW = 118; ty = 50
scale = 34
def X(t): return x0 + (t + 6) * scale
for r, (name, freeze, slow, sh, shs, cam, lines, snd) in enumerate(TIERS):
    y = ty + r * ROW
    d.rectangle([10, y, W - 10, y + ROW - 8], outline=(70, 72, 84))
    d.text((20, y + 8), name, font=FB, fill=(240, 240, 245))
    d.text((20, y + 34), "sound: " + snd, font=FS, fill=(170, 175, 190))
    for t in range(-6, 28):
        d.line([X(t), y + 6, X(t), y + ROW - 14], fill=(46, 48, 58) if t else (200, 200, 90))
        if t % 2 == 0: d.text((X(t) + 2, y + ROW - 24), str(t), font=FS, fill=(110, 114, 130))
    lanes = [("foe frozen", (110, 170, 255), 0, freeze), ("attacker slowed" if slow else "attacker: own clip holds 6", (255, 150, 90), 0, slow or 6),
             ("shake %.2f" % sh, (240, 110, 150), 4 if r == 3 else 0, round(shs * 20)), ("focus lines" if lines else "", (235, 235, 240), 0, lines)]
    if cam: lanes.append((cam, (130, 230, 150), -4 if r == 3 else 0, 11 if r == 3 else 4))
    if r == 3: lanes[-1] = (cam, (130, 230, 150), -4, 11)
    for k, (label, col, a, n) in enumerate(lanes):
        if not n: continue
        yy = y + 10 + k * 17
        d.rectangle([X(a), yy, X(a + n), yy + 12], fill=col)
        d.text((X(a + n) + 6, yy - 2), label, font=FS, fill=col)
    if r == 3:
        d.rectangle([X(0), y + 6, X(0) + 8, y + ROW - 14], fill=(255, 244, 200)); d.text((X(0) - 40, y + ROW - 40), "flash", font=FS, fill=(255, 244, 200))
        d.text((X(12), y + ROW - 40), "burst at +4: 2.5-block fire, foe stunned 30", font=FS, fill=(255, 190, 90))
# ---------------- the finisher's camera: top view and side view
by = ty + 4 * ROW + 16
d.text((20, by), "Finisher camera, Ember Dagger hit 4 with five seeds (ticks counted from the start of hit 4; hit lands on 10)", font=FB, fill=(255, 230, 120))
SH = [(6, 2.8, 1.0, 3.0, "OutCubic 2t", (120, 200, 255)), (8, 2.2, 0.8, 2.6, "Linear 2t", (120, 255, 190)), (10, 1.3, 1.0, 1.7, "InCubic 2t  +flash, lines", (255, 240, 130)), (14, 3.6, 0.6, 2.0, "OutBack 3t  +shake 0.6", (255, 150, 110))]
def panel(ox, oy, title, proj, w=700, h=560, S=105, fx_=0.62, fy_=0.72):
    d.rectangle([ox, oy, ox + w, oy + h], outline=(70, 72, 84)); d.text((ox + 10, oy + 8), title, font=F, fill=(220, 220, 230))
    cx, cy = ox + w * fx_, oy + h * fy_
    pt = lambda back, side, up: (cx + proj(back, side, up)[0] * S, cy - proj(back, side, up)[1] * S)
    for g in range(-5, 3):
        a, b = pt(-g, -3, 0), pt(-g, 3, 0)
    # foe and attacker
    fx, fy = pt(0, 0, 0); ax, ay = pt(1.7, 0, 0)
    return pt, (fx, fy), (ax, ay)
# top view: x = side (right), y = forward (towards foe is up)
pt, f, a = panel(20, by + 34, "top view (attacker below, foe above; D = attacker to foe)", lambda back, side, up: (side, -back), S=95, fx_=0.4, fy_=0.2)
d.ellipse([f[0] - 22, f[1] - 22, f[0] + 22, f[1] + 22], outline=(255, 120, 90), width=3); d.text((f[0] + 28, f[1] - 8), "foe P", font=F, fill=(255, 150, 120))
d.ellipse([a[0] - 18, a[1] - 18, a[0] + 18, a[1] + 18], outline=(120, 220, 220), width=3); d.text((a[0] + 24, a[1] - 8), "attacker (leaps in from 1.7 back)", font=F, fill=(150, 230, 230))
pass
prev = None
for t, back, side, up, ease, col in SH:
    x, y = pt(back, side, up)
    d.line([x, y, f[0], f[1]], fill=tuple(int(c * 0.45) for c in col), width=1)
    if prev: d.line([prev[0], prev[1], x, y], fill=(230, 230, 235), width=2)
    d.rectangle([x - 9, y - 7, x + 9, y + 7], fill=col); d.text((x + 14, y - 8), f"t{t}  {ease}", font=FS, fill=col); prev = (x, y)
ang = [math.degrees(math.atan2(s, b)) for _, b, s, _, _, _ in SH]
d.text((30, by + 34 + 530), f"horizontal sweep about the foe: {max(ang) - min(ang):.0f} deg   |   locked t6..t17 = 11 ticks   |   t17: camera.clear()", font=FS, fill=(200, 205, 215))
# side view: x = -back, y = up
pt, f, a = panel(760, by + 34, "side view (heights in blocks)", lambda back, side, up: (-back + 1.0, up * 0.9))
g0, g1 = pt(4.6, 0, 0), pt(-1.6, 0, 0); d.line([g0[0], g0[1], g1[0], g1[1]], fill=(120, 124, 140), width=2)
d.rectangle([f[0] - 16, f[1] - 190, f[0] + 16, f[1]], outline=(255, 120, 90), width=3); d.text((f[0] + 22, f[1] - 200), "foe (2 blocks)", font=FS, fill=(255, 150, 120))
arc = [pt(1.7 + 0.4 - 2.1 * k, 0, 1.25 * math.sin(math.pi * min(1, k * 1.05))) for k in [i / 12 for i in range(13)]]
d.line([c for q in arc for c in q], fill=(120, 220, 220), width=3); d.text((arc[5][0] - 150, arc[5][1] - 26), "leap (apex about t7), lands t10", font=FS, fill=(150, 230, 230))
prev = None
for t, back, side, up, ease, col in SH:
    x, y = pt(back, side, up); look = pt(0, 0, 1.0 if t != 10 else 0.9)
    d.line([x, y, look[0], look[1]], fill=tuple(int(c * 0.45) for c in col), width=1)
    if prev: d.line([prev[0], prev[1], x, y], fill=(230, 230, 235), width=2)
    d.rectangle([x - 9, y - 7, x + 9, y + 7], fill=col); d.text((x - 60, y - 26), f"t{t}  h={up}", font=FS, fill=col); prev = (x, y)
d.text((770, by + 34 + 530), "high behind the leap -> down with it -> hard in at the hit -> thrown back by the burst -> handed back", font=FS, fill=(200, 205, 215))
img.save(out)
