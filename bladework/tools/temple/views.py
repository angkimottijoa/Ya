"""Pictures of the temple. usage: views.py <temple.npz> <textures dir> <vox.so> <outdir> [name ...]     env: W H SPP AO"""
import sys, os, ctypes, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
SIDE = {'smooth_stone_slab': 'smooth_stone', 'quartz_block': 'quartz_block', 'lantern': None, 'iron_chain': None, 'gold_block': 'gold_block'}
FLAT = {'yellow_stained_glass_pane': (226, 178, 74), 'orange_stained_glass_pane': (206, 116, 44), 'light_blue_stained_glass_pane': (120, 170, 196), 'end_rod': (250, 238, 200), 'lantern': (255, 196, 110), 'iron_chain': (62, 66, 80), 'iron_bars': (92, 94, 98), 'water': (52, 92, 120)}
def base(n):
    b = n.split('|')[0]
    for a, c in (('_stairs', ''), ('_slab', ''), ('_wall', '')):
        if b.endswith(a):
            b = b[:-len(a)]; return {'quartz': 'quartz_block', 'smooth_quartz': 'quartz_block', 'stone_brick': 'stone_bricks', 'tuff_brick': 'tuff_bricks', 'deepslate_brick': 'deepslate_bricks', 'deepslate_tile': 'deepslate_tiles', 'prismarine': 'prismarine'}.get(b, b)
    return b
def shape(n):
    b, s = (n.split('|') + [''])[:2]; c = [(0, 0, 0, 1, 1, 1)]
    if s in ('top', 'bottom'): return [(0, .5, 0, 1, 1, 1)] if s == 'top' else [(0, 0, 0, 1, .5, 1)]
    if 'stairs' in b:
        d, u = s[0], len(s) > 1; back = {'E': (.5, 0, 1, 1), 'W': (0, 0, .5, 1), 'S': (0, .5, 1, 1), 'N': (0, 0, 1, .5)}[d]; lo, hi = ((.5, 1), (0, .5)) if u else ((0, .5), (.5, 1)); return [(0, lo[0], 0, 1, lo[1], 1), (back[0], hi[0], back[1], back[2], hi[1], back[3])]
    if b == 'end_rod': return [(.44, 0, .44, .56, 1, .56)]
    if s == 'post': return [(.25, 0, .25, .75, 1, .75)]
    if s in 'xz' and s: return [(0, 0, .44, 1, 1, .56)] if s == 'x' else [(.44, 0, 0, .56, 1, 1)]
    if b == 'lantern': return [(.31, .06, .31, .69, .5, .69), (.45, .5, .45, .55, 1, .55)]
    if b == 'iron_chain': return [(.44, 0, .44, .56, 1, .56)]
    return c
def load(npz, tex):
    d = np.load(npz, allow_pickle=False); names, g = [str(v) for v in d['names']], d['grid'].astype(np.uint16); T, idx, inf, bx = [], {}, [], []
    def t(n, top=False):
        k = (n, top)
        if k in idx: return idx[k]
        if n in FLAT: a = np.zeros((16, 16, 4), np.uint8); a[..., :3] = FLAT[n]; a[..., 3] = 255; a[::15] = a[::15] * .8 // 1; a[..., 3] = 255
        else:
            p = [f'{tex}/{n}-top.png'] if top else []; p = next((q for q in p + [f'{tex}/{n}.png', f'/home/user/Ya/assets/blocks/{n}-top.png' if top else '', f'/home/user/Ya/assets/blocks/{n}.png'] if q and os.path.exists(q)), None)
            if p is None: raise SystemExit('no texture: ' + n)
            a = np.array(Image.open(p).convert('RGBA'))[:16, :16]
        idx[k] = len(T); T.append(a); return idx[k]
    inf.append([0] * 7)
    for n in names[1:]:
        b, bs = base(n), shape(n); kind = 2 if 'glass' in b else 3 if b == 'water' else 1 if b in ('spruce_leaves', 'iron_bars') else 0
        inf.append([kind, len(bx), len(bs), t(b), t(b, True), {'lantern': 15, 'end_rod': 12}.get(b, 0), int(bs == [(0, 0, 0, 1, 1, 1)])]); bx += bs
    return names, g, np.stack(T), np.array(inf, np.int32), np.array(bx, np.float32)
#            sun direction        sun colour        sky top          horizon          below            haze
DAY = [(-.62, .52, -.50), (3.0, 2.35, 1.6), (.07, .15, .33), (.62, .56, .48), (.16, .18, .23), .00035]
DUSK = [(-.80, .30, -.42), (3.2, 1.85, .95), (.05, .09, .22), (.80, .46, .28), (.13, .12, .18), .0006]
REAR = [(.75, .42, .35), *DAY[1:]]
IN = [(-.60, .50, -.55), (4.5, 3.4, 2.2), (.22, .32, .50), (.80, .72, .60), (.36, .38, .42), .0008]
VIEWS = {          # camera, looking at, angle, light, exposure
 'whole': ((-128, 132, -92), (92, 158, 205), 50, DAY, 1.0), 'front': ((97, 104, -70), (96, 160, 200), 60, DUSK, 1.05), 'bridge': ((99, 89, 33), (95, 140, 170), 74, DUSK, 1.1), 'court': ((86, 88.5, 107), (100, 146, 185), 84, DAY, 1.05), 'aerial': ((330, 262, -30), (96, 146, 206), 46, DAY, 1.0), 'back': ((335, 215, 420), (92, 160, 220), 50, REAR, 1.05),
 'nave': ((95, 108.5, 176), (97, 124, 232), 76, IN, 1.9), 'hall': ((96.5, 111, 238), (96.5, 119, 276), 88, IN, 1.9), 'halltop': ((112, 107, 246), (90, 146, 266), 90, IN, 1.9), 'west': ((52, 112, 128), (104, 152, 185), 66, DAY, 1.0)}
def draw(lib, W_, name, light=None, size=(1280, 800), spp=6, ao=3):
    names, g, T, inf, bx, lt = W_; c, l, a, e, ex = VIEWS[name]; e = light or e; env = np.array([*e[0], *e[1], *e[2], *e[3], *e[4], e[5]], np.float32); cam = np.array([*c, *l, a], np.float32); w, h = size; out = np.zeros((h, w, 3), np.float32); P = lambda v: v.ctypes.data_as(ctypes.c_void_p)
    lib.render(P(g), *g.shape, P(T), P(inf), P(bx), P(lt), P(cam), P(env), w, h, spp, ao, P(out)); o = out * ex * .92; o = np.clip((o * (2.51 * o + .03)) / (o * (2.43 * o + .59) + .14), 0, 1) ** (1 / 2.2); return Image.fromarray((o * 255 + .5).astype(np.uint8))
if __name__ == '__main__':
    npz, tex, so, out = sys.argv[1:5]; lib = ctypes.CDLL(so); names, g, T, inf, bx = load(npz, tex); g = np.ascontiguousarray(g); T = np.ascontiguousarray(T); lt = np.zeros(g.shape, np.float32); P = lambda v: v.ctypes.data_as(ctypes.c_void_p); lib.lampgrid(P(g), *g.shape, P(inf), P(lt)); os.makedirs(out, exist_ok=True)
    E = os.environ.get
    for n in sys.argv[5:] or VIEWS: draw(lib, (names, g, T, inf, bx, lt), n, None, (int(E('W', 1280)), int(E('H', 800))), int(E('SPP', 6)), int(E('AO', 3))).save(f'{out}/{n}.png'); print(n, flush=True)
