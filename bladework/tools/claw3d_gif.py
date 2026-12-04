# Animated preview of the 3D claw (player view at real speed and x4 slow, then an orbit): python3 tools/claw3d_gif.py
import sys, math; sys.path.insert(0, "tools")
import numpy as np
from PIL import Image, ImageDraw
import claw3d as c3
W, H = 480, 360
frames = []
def lab(im, s):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 18), fill=(20, 20, 28)); d.text((6, 4), s, fill=(255, 255, 255)); return im
pv = c3.VIEWS[0][1]
# real speed, 20 fps
for i in range(20):
    t = i / 20; frames.append((lab(c3.render(c3.Cam(W=W, H=H, **pv), t), f"player's eye - real speed  t={t:.2f}s"), 50))
frames.append((lab(Image.new("RGB", (W, H), (30, 30, 40)), "slow motion x4"), 600))
for i in range(36):
    t = i / 40; frames.append((lab(c3.render(c3.Cam(W=W, H=H, **pv), t), f"player's eye - slow x4  t={t:.3f}s"), 100))
# orbit at the hold
for i in range(24):
    a = i / 24 * 2 * math.pi; eye = (6.0 * math.sin(a), 2.6, 1.6 - 6.0 * math.cos(a))
    frames.append((lab(c3.render(c3.Cam(W=W, H=H, eye=eye, at=(0, 1.1, 1.8)), 0.4), "orbit around it (held at 0.4s)"), 120))
ims = [f.convert("P", palette=Image.ADAPTIVE, colors=128) for f, _ in frames]
ims[0].save("previews/tiger_claw_3d.gif", save_all=True, append_images=ims[1:], duration=[d for _, d in frames], loop=0)
print(len(ims))
