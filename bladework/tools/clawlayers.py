"""The White Tiger's claw mark, step 1 of 3: its layer structure only (no colour yet - each layer a flat grey).

One claw mark is three layers stacked:
    L1  body     the torn mark itself: stabbed in at a needle point, widest a quarter along, drawn out to a long
                 point, its tail splitting in two
    L2  gash     the opening inside it: a thin slit a little below the middle, shorter than the body at both ends
    L3  edge     the lit line along the upper lip, and the flash at the claw's tip while it tears
Three claw marks (one paw) make the swipe. Over time: L3 leads (the tip passes), L1 tears open behind it, L2 opens
last; they hold; then L2 closes, L1 thins, L3 goes out.

    python3 tools/clawlayers.py out.png
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

W, H = 520, 96
L1C, L2C, L3C, INK, BG = (176, 176, 176), (64, 64, 64), (255, 255, 255), (0, 0, 0), (214, 220, 226)


def masks(head=1.0, open1=1.0, open2=1.0, edge=1.0, tail=0.0, bend=0.0):
    """The three layers of one claw mark as masks. head: how far along the tip has come (0..1); open1/open2: how
    open the body / the gash are (0..1); edge: how much of the lit line is left; tail: how much has gone from the start."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float); s = xx / (W - 1); c = H / 2 + bend * (s - 0.5) ** 2 * 40 - 6 * s
    prof = np.clip(s / 0.25, 0, 1) ** 0.55 * np.clip((1 - s) / 0.75, 0, 1) ** 1.25
    live = (s <= head) & (s >= tail) & (s > 0.004)
    lag = np.clip((head - s) / 0.12, 0, 1)                                                  # (just behind the tip it is still opening)
    hw1 = (H / 2 - 22) * prof * open1 * (0.35 + 0.65 * lag)
    d = yy - c
    l1 = live & (np.abs(d) < hw1) & (hw1 > 0.8)
    for off in (-1, 1):                                                                     # (the tail splitting in two)
        v = np.clip((s - 0.72) / 0.28, 0, 1); wq = (H * 0.04) * (1 - v) * open1 + 0.6
        l1 |= live & (s > 0.72) & (np.abs(yy - c - off * H * 0.13 * v ** 1.4) < wq)
    g2 = np.clip((s - 0.08) / 0.2, 0, 1) * np.clip((0.8 - s) / 0.35, 0, 1)
    hw2 = hw1 * 0.3 * g2 * open2
    l2 = l1 & (np.abs(d - hw1 * 0.12) < hw2) & (hw2 > 0.5)
    e0 = 0.05 + (1 - edge) * 0.9
    l3 = live & (s > e0) & (s < 0.9) & (np.abs(d + hw1 * 0.82) < 1.2 + 2.2 * prof) & (hw1 > 0.8)
    flash = np.zeros_like(l1)
    if 0 < head < 1:                                                                        # (the tip's flash, a four-pointed star)
        hx, hy = head * (W - 1), H / 2 + bend * (head - 0.5) ** 2 * 40 - 6 * head; sz = 18
        flash = (np.abs(xx - hx) / sz) ** 0.5 + (np.abs(yy - hy) / sz) ** 0.5 < 1
    return l1, l2, l3 | flash


def paint(ms, layers=(1, 2, 3), bg=BG):
    l1, l2, l3 = ms; img = np.zeros((H, W, 3)); img[:] = bg
    def put(m, col):
        if not m.any(): return
        ring = np.zeros_like(m)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)): ring |= np.roll(m, (dy, dx), (0, 1))
        ring[0, :] = ring[-1, :] = False; ring[:, 0] = ring[:, -1] = False
        img[ring & ~m] = INK; img[m] = col
    if 1 in layers: put(l1, L1C)
    if 2 in layers: put(l2, L2C)
    if 3 in layers: put(l3, L3C)
    return Image.fromarray(img.astype(np.uint8))


def sheet(out):
    pad = 14; cols = 4; cw = W + pad; im = Image.new("RGB", (cw * cols + pad, 1500), (245, 245, 245)); d = ImageDraw.Draw(im)
    y = 10
    d.text((pad, y), "1) one claw mark = 3 layers (L1 body / L2 gash / L3 edge+tip flash)", fill=(0, 0, 0)); y += 18
    full = masks(head=0.62)
    for k, (lab, lay) in enumerate((("L1 body", (1,)), ("L2 gash", (2,)), ("L3 edge + tip flash", (3,)), ("L1+L2+L3", (1, 2, 3)))):
        ms = full if k else masks(head=0.62)
        im.paste(paint(ms, lay), (pad + k * cw, y + 14)); d.text((pad + k * cw, y), lab, fill=(0, 0, 0))
    y += H + 30
    d.text((pad, y), "   (finished, held)", fill=(0, 0, 0)); y += 14
    for k, lay in enumerate(((1,), (2,), (3,), (1, 2, 3))): im.paste(paint(masks(), lay), (pad + k * cw, y))
    y += H + 24
    d.text((pad, y), "2) the swipe = 3 claw marks of one paw (front view: stacked, nearly level, running a little down to the right)", fill=(0, 0, 0)); y += 18
    paw = Image.new("RGB", (W + 120, H * 3 - 40), BG)
    for j, (dx, dy) in enumerate(((40, 0), (0, H - 22), (30, 2 * H - 44))):
        part = paint(masks(), (1, 2, 3)); mask = Image.fromarray(((np.asarray(part) != BG).any(2) * 255).astype(np.uint8))
        paw.paste(part, (dx, dy), mask)
    im.paste(paw, (pad, y)); y += paw.height + 24
    d.text((pad, y), "3) over time (one claw): L3 leads, L1 tears open behind it, L2 opens last; hold; L2 closes, L1 thins, L3 goes out", fill=(0, 0, 0)); y += 18
    steps = [("0.02s tip enters", dict(head=0.15, open2=0)), ("0.05s", dict(head=0.5, open2=0.2)), ("0.08s", dict(head=0.85, open2=0.5)),
             ("0.12s torn through", dict(head=1.0, open2=0.8)), ("0.2-0.5s hold", dict()), ("0.55s gash closing", dict(open2=0.3, edge=0.7)),
             ("0.65s body thinning", dict(open1=0.6, open2=0, edge=0.3)), ("0.75s going", dict(open1=0.35, open2=0, edge=0, tail=0.5))]
    for k, (lab, kw) in enumerate(steps):
        x0 = pad + (k % cols) * cw; y0 = y + (k // cols) * (H + 30)
        d.text((x0, y0), lab, fill=(0, 0, 0)); im.paste(paint(masks(**kw)), (x0, y0 + 14))
    y += 2 * (H + 30) + 10
    im.crop((0, 0, im.width, y)).save(out)


if __name__ == "__main__":
    sheet(sys.argv[1] if len(sys.argv) > 1 else "claw_layers.png")
