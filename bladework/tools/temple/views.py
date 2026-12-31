"""Pictures of the temple. usage: views.py <temple.npz> <textures dir> <vox.so> <outdir> [name ...]     env: W H SPP AO"""
import sys, os, ctypes, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
SIDE = {'smooth_stone_slab': 'smooth_stone', 'quartz_block': 'quartz_block', 'lantern': None, 'iron_chain': None, 'gold_block': 'gold_block'}
FLAT = {'red_stained_glass': (196, 30, 38), 'orange_stained_glass': (226, 122, 40), 'lime_stained_glass_pane': (156, 190, 140), 'green_stained_glass_pane': (84, 150, 118), 'cyan_stained_glass_pane': (66, 112, 130), 'purple_stained_glass_pane': (98, 82, 128), 'light_gray_stained_glass': (112, 134, 134), 'yellow_stained_glass': (226, 178, 74), 'light_gray_stained_glass_pane': (150, 168, 164), 'yellow_stained_glass_pane': (226, 178, 74), 'orange_stained_glass_pane': (206, 116, 44), 'light_blue_stained_glass_pane': (120, 170, 196), 'end_rod': (250, 238, 200), 'lantern': (255, 196, 110), 'iron_chain': (62, 66, 80), 'iron_bars': (92, 94, 98), 'water': (52, 92, 120)}
def base(n):
    b = n.split('|')[0]
    for a, c in (('_stairs', ''), ('_slab', ''), ('_wall', ''), ('_fence', '')):
        if b.endswith(a) and b != 'mangrove_roots':
            b = b[:-len(a)]; return {'quartz': 'quartz_block', 'smooth_quartz': 'quartz_block', 'stone_brick': 'stone_bricks', 'brick': 'bricks', 'nether_brick': 'nether_bricks', 'mud_brick': 'mud_bricks', 'dark_oak': 'dark_oak_planks', 'spruce': 'spruce_planks', 'tuff_brick': 'tuff_bricks', 'deepslate_brick': 'deepslate_bricks', 'deepslate_tile': 'deepslate_tiles', 'prismarine': 'prismarine'}.get(b, b)
    return b
def shape(n):
    b, s = (n.split('|') + [''])[:2]; c = [(0, 0, 0, 1, 1, 1)]
    if s in ('top', 'bottom'): return [(0, .5, 0, 1, 1, 1)] if s == 'top' else [(0, 0, 0, 1, .5, 1)]
    if 'stairs' in b:
        d, u = s[0], len(s) > 1; back = {'E': (.5, 0, 1, 1), 'W': (0, 0, .5, 1), 'S': (0, .5, 1, 1), 'N': (0, 0, 1, .5)}[d]; lo, hi = ((.5, 1), (0, .5)) if u else ((0, .5), (.5, 1)); return [(0, lo[0], 0, 1, lo[1], 1), (back[0], hi[0], back[1], back[2], hi[1], back[3])]
    if b in ('web', 'vine', 'wheat', 'carrots', 'potatoes') and not s: return [(0, 0, .5, 1, 1, .501), (.5, 0, 0, .501, 1, 1)]
    if b == 'end_rod': return [(.44, 0, .44, .56, 1, .56)]
    if s == 'post' and 'fence' in b: return [(.375, 0, .375, .625, 1, .625)]
    if s == 'post': return [(.25, 0, .25, .75, 1, .75)]
    if s in 'xz' and s: return [(0, 0, .44, 1, 1, .56)] if s == 'x' else [(.44, 0, 0, .56, 1, 1)]
    if b == 'lantern': return [(.31, .06, .31, .69, .5, .69), (.45, .5, .45, .55, 1, .55)]
    if s[:1] == 'v': return [{'E': (.94, 0, 0, .99, 1, 1), 'W': (.01, 0, 0, .06, 1, 1), 'S': (0, 0, .94, 1, 1, .99), 'N': (0, 0, .01, 1, 1, .06)}[s[1]]]
    if b == 'iron_chain': return [(.44, 0, .44, .56, 1, .56)]
    return c
def cut(g, c):                                                                                  # CUT='x>90,y>40': take that part away, to look inside
    for p in (c or '').split(','):
        if p: a, o, k = 'xyz'.index(p[0]), p[1], int(p[2:]); s = [slice(None)] * 3; s[a] = slice(k, None) if o == '>' else slice(0, k); g[tuple(s)] = 0
    return g
def load(npz, tex):
    d = np.load(npz, allow_pickle=False); names, g = [str(v) for v in d['names']], d['grid'].astype(np.uint16); T, idx, inf, bx = [], {}, [], []
    def t(n, top=False):
        k = (n, top)
        if k in idx: return idx[k]
        if n == 'iron_bars': a = np.zeros((16, 16, 4), np.uint8); a[:, 1::4] = a[14:] = (96, 98, 102, 255); a[:, 2::4] = (62, 64, 68, 255)
        elif n in FLAT: a = np.zeros((16, 16, 4), np.uint8); a[..., :3] = FLAT[n]; a[..., 3] = 255; a[::15] = a[::15] * .8 // 1; a[..., 3] = 255
        else:
            p = [f'{tex}/{n}-top.png'] if top else []; p = next((q for q in p + [f'{tex}/{n}.png', f'/home/user/Ya/assets/blocks/{n}-top.png' if top else '', f'/home/user/Ya/assets/blocks/{n}.png'] if q and os.path.exists(q)), None)
            if p is None: raise SystemExit('no texture: ' + n)
            a = np.array(Image.open(p).convert('RGBA'))[:16, :16]
        idx[k] = len(T); T.append(a); return idx[k]
    inf.append([0] * 7)
    for n in names[1:]:
        b, bs = base(n), shape(n); kind = 2 if 'glass' in b or b == 'ice' else 3 if b == 'water' else 1 if b.endswith('leaves') or b in ('iron_bars', 'vine', 'web', 'pointed_dripstone', 'wheat', 'carrots', 'potatoes') else 0
        inf.append([kind, len(bx), len(bs), t(b), t(b, True), {'lantern': 15, 'end_rod': 12, 'ochre_froglight': 15, 'lava': 13, 'lime_stained_glass_pane': 8, 'green_stained_glass_pane': 7, 'cyan_stained_glass_pane': 6, 'purple_stained_glass_pane': 4, 'glowstone': 15, 'sea_lantern': 14, 'shroomlight': 14, 'verdant_froglight': 14, 'pearlescent_froglight': 14, 'magma_block': 5, 'crying_obsidian': 7}.get(b, 0), int(bs == [(0, 0, 0, 1, 1, 1)])]); bx += bs
    return names, g, np.stack(T), np.array(inf, np.int32), np.array(bx, np.float32)
#            sun direction        sun colour        sky top          horizon          below            haze
DAY = [(-.62, .52, -.50), (3.0, 2.35, 1.6), (.07, .15, .33), (.62, .56, .48), (.16, .18, .23), .00035]
DUSK = [(-.80, .30, -.42), (3.2, 1.85, .95), (.05, .09, .22), (.80, .46, .28), (.13, .12, .18), .0006]
REAR = [(.75, .42, .35), *DAY[1:]]
IN = [(-.60, .50, -.55), (4.5, 3.4, 2.2), (.22, .32, .50), (.80, .72, .60), (.36, .38, .42), .0008]
EVE = [(-.84, .20, -.50), (.92, .52, .32), (.030, .052, .13), (.33, .25, .26), (.035, .042, .075), .00026]
CAVE = [(-.45, .80, -.40), (1.6, 1.45, 1.35), (.09, .10, .14), (.17, .17, .20), (.09, .09, .11), .0011]
DEEP = [(-.45, .80, -.40), (1.7, 1.6, 1.5), (.07, .075, .085), (.10, .10, .11), (.06, .06, .07), .0014]
NIGHT = [(-.60, .62, -.50), (.62, .60, .66), (.012, .016, .034), (.026, .034, .060), (.016, .020, .036), .0005]
EARTH = [(-.45, .75, -.45), (1.5, 1.3, 1.1), (.05, .045, .05), (.12, .105, .10), (.075, .062, .055), .0007]
NOON = [(-.66, .46, -.52), (1.75, 1.30, .88), (.085, .135, .25), (.50, .44, .40), (.085, .095, .135), .00035]
CLEAR = NOON[:5] + [.00004]
VIEWS = {
 'farm': ((960, 1100, 1060), (960, 46, 330), 47, CLEAR, 1.05), 'plot': ((1540, 78, 432), (1518, 44, 385), 70, NOON, 1.1), 'shops': ((30, 55, 16), (36, 48, 40), 92, NOON, 1.15), 'cell': ((32, 36, 62), (32, 9, 30), 62, CLEAR, 1.35), 'f7': ((1551, 190, 640), (1530, 40, 415), 66, NOON, 1.05), 'f1': ((52, 78, 338), (52, 44, 296), 60, NOON, 1.05), 'f4': ((390, 112, 382), (390, 42, 300), 60, NOON, 1.05),
 'lineup': ((796, 560, -900), (796, 56, 170), 26, CLEAR, 1.05),
 'k3i': ((60, 60, 46), (92, 50, 92), 84, NOON, 1.2), 'k1i': ((72, 60, 44), (46, 50, 58), 88, NOON, 1.2), 'k1h': ((53, 52, 40), (53, 54, 60), 84, NOON, 1.4), 'k4h': ((99, 48, 76), (95, 53, 100), 84, NOON, 1.5), 'k7h': ((188, 65, 160), (183, 74, 190), 92, NOON, 1.5), 'k7r': ((184, 86, 173), (184, 88, 200), 90, IN, 1.6), 'k7g': ((134, 68, 302), (226, 46, 276), 84, NOON, 1.2), 'k6g': ((118, 64, 258), (192, 46, 236), 84, NOON, 1.2), 'k7s': ((168, 62, 62), (104, 48, 92), 84, NOON, 1.2), 'k5i': ((168, 64, 92), (112, 56, 130), 86, NOON, 1.2), 'k2i': ((66, 58, 34), (42, 48, 70), 84, NOON, 1.2),
 'k1': ((-26, 107, -40), (53, 51, 49), 46, NOON, 1.0), 'k1f': ((55, 53, 5), (53, 58, 53), 78, NOON, 1.05), 'k1b': ((132, 115, 132), (53, 48, 53), 46, NOON, 1.0), 'k1t': ((53, 200, 33), (53, 46, 49), 42, NOON, 1.0),
 'k2': ((-32, 120, -48), (64, 52, 60), 46, NOON, 1.0), 'k2f': ((66, 54, 6), (64, 60, 64), 78, NOON, 1.05), 'k2b': ((160, 129, 160), (64, 49, 64), 46, NOON, 1.0), 'k2t': ((64, 232, 44), (64, 46, 60), 42, NOON, 1.0),
 'k3': ((-40, 138, -60), (80, 54, 76), 46, NOON, 1.0), 'k3f': ((82, 55, 12), (80, 62, 80), 78, NOON, 1.05), 'k3b': ((200, 150, 200), (80, 49, 80), 46, NOON, 1.0), 'k3t': ((80, 278, 60), (80, 46, 76), 42, NOON, 1.0),
 'k4': ((-48, 156, -72), (96, 56, 92), 46, NOON, 1.0), 'k4f': ((98, 56, 12), (96, 65, 96), 78, NOON, 1.05), 'k4b': ((240, 171, 240), (96, 50, 96), 46, NOON, 1.0), 'k4t': ((96, 324, 76), (96, 46, 92), 42, NOON, 1.0),
 'k5': ((-64, 193, -96), (128, 59, 124), 46, NOON, 1.0), 'k5f': ((130, 57, 12), (128, 68, 128), 78, NOON, 1.05), 'k5b': ((320, 212, 320), (128, 51, 128), 46, NOON, 1.0), 'k5t': ((128, 417, 108), (128, 46, 124), 42, NOON, 1.0),
 'k6': ((-79, 228, -118), (158, 62, 154), 46, NOON, 1.0), 'k6f': ((160, 58, 14), (158, 71, 158), 78, NOON, 1.05), 'k6b': ((395, 251, 395), (158, 52, 158), 46, NOON, 1.0), 'k6t': ((158, 504, 138), (158, 46, 154), 42, NOON, 1.0),
 'k7': ((-92, 258, -138), (184, 66, 180), 46, NOON, 1.0), 'k7f': ((186, 59, 12), (184, 76, 184), 78, NOON, 1.05), 'k7b': ((460, 285, 460), (184, 54, 184), 46, NOON, 1.0), 'k7t': ((184, 580, 164), (184, 46, 180), 42, NOON, 1.0),
 'g_top': ((420, 200, 230), (424, 92, 300), 70, NOON, 1.1), 'g_eye': ((376, 96, 250), (420, 96, 320), 88, NOON, 1.2), 'g_long': ((348, 112, 252), (440, 90, 300), 80, NOON, 1.1), 'g_all': ((326, 260, 130), (326, 92, 290), 72, NOON, 1.0),
 'p_dome': ((326, 124, 446), (326, 200, 452), 104, IN, .9), 'p_near': ((226, 236, 300), (326, 206, 446), 66, NOON, 1.0), 'p_whole': ((36, 250, -110), (318, 138, 400), 58, NOON, 1.0), 'p_front': ((326, 74, 104), (326, 116, 200), 84, NOON, 1.05), 'p_above': ((452, 330, 136), (326, 150, 430), 64, NOON, 1.0), 'p_wall': ((400, 90, 96), (330, 96, 190), 70, NOON, 1.0), 'p_garden': ((390, 118, 262), (330, 160, 420), 78, NOON, 1.0), 'p_court': ((344, 126, 366), (308, 160, 400), 100, NOON, 1.5), 'p_hall': ((326, 126, 414), (326, 142, 446), 98, IN, .75), 'p_town': ((334, 68, 166), (322, 104, 250), 92, NOON, 1.1),
 'warren8': ((56.3, 63, 204.2), (40.3, 62, 208.2), 92, EARTH, 3.4), 'warren9': ((39.2, 63.9, 121.2), (46.2, 63, 108.0), 92, EARTH, 3.4), 
 'warren6': ((132, 95, 100), (100, 66, 92), 98, EARTH, 3.2), 'warren7': ((178, 78, 60), (183, 62, 118), 92, EARTH, 3.4), 'cast1': ((-24, 150, -60), (112, 58, 112), 54, NIGHT, 5.0),
 'warren1': ((112, 70, -38), (116, 62, 116), 76, EARTH, 2.0), 'warren2': ((93, 61, 104), (118, 84, 86), 102, EARTH, 3.4), 'warren3': ((180, 62, 57), (179, 73, 120), 92, EARTH, 3.2), 'warren4': ((116, 19, 121), (116, 29, 84), 90, EARTH, 4.2), 'warren5': ((199, 60, 99), (188, 59, 95), 94, EARTH, 3.6),
 'aurora1': ((0, 178, -62), (122, 108, 122), 58, NIGHT, 3.4), 'aurora2': ((122, 131, 50), (121, 114, 112), 96, NIGHT, 4.2), 'aurora3': ((144, 94, 102), (104, 118, 134), 98, NIGHT, 4.2), 'aurora4': ((168, 116, 150), (112, 88, 112), 90, NIGHT, 4.2), 'aurora5': ((78, 72, 78), (128, 108, 126), 90, NIGHT, 3.4),
 'pyramid1': ((-14, 100, -46), (102, 58, 150), 58, DUSK, 1.0), 'pyramid2': ((300, 150, 20), (100, 45, 150), 52, DAY, .95), 'pyramid3': ((100, 36, 155), (100, 40, 187), 92, CAVE, 2.6), 'pyramid4': ((96, 15, 147), (102, 20, 188), 94, CAVE, 2.8),
 'clockwork1': ((88, 178, 30), (88, 26, 116), 50, CAVE, 2.6), 'clockwork2': ((88, 50, 58), (90, 32, 112), 92, CAVE, 2.9), 'clockwork3': ((70, 28, 104), (110, 52, 124), 96, CAVE, 3.2), 'clockwork4': ((126, 29, 77), (84, 38, 62), 90, CAVE, 3.2),
 'fleet1': ((95, 34, 66), (98, 42, 130), 94, DEEP, 2.7), 'fleet2': ((98, 50, 176), (92, 30, 100), 88, DEEP, 2.7), 'fleet3': ((86, 29, 188), (97, 35, 236), 92, DEEP, 2.7), 'fleet4': ((95, 215, 20), (95, 24, 150), 48, DEEP, 2.6),
 'forge1': ((95, 38, 72), (95, 52, 140), 94, CAVE, 2.6), 'forge2': ((140, 62, 84), (84, 38, 160), 86, CAVE, 2.6), 'forge3': ((95, 40, 188), (95, 45, 230), 94, CAVE, 2.6), 'forge4': ((95, 225, 20), (95, 34, 150), 48, CAVE, 1.6),
 'sunken1': ((95, 38, 52), (95, 44, 130), 88, CAVE, 3.3), 'sunken2': ((95, 52, 74), (112, 30, 130), 88, CAVE, 3.3), 'sunken3': ((95, 33, 186), (95, 37, 230), 94, CAVE, 3.3), 'sunken4': ((95, 215, 20), (95, 26, 150), 48, CAVE, 2.0),
 'spider1': ((101, 182, 82), (62, 120, 66), 98, CAVE, 3.0), 'spider2': ((98, 84, 92), (56, 62, 58), 94, CAVE, 3.4), 'spider3': ((108, 18, 96), (60, 32, 58), 92, CAVE, 3.4), 'spider4': ((-90, 170, 40), (75, 92, 75), 56, CAVE, 1.8),
 'c_whole': ((-95, 222, -100), (205, 122, 215), 48, EVE, 1.8), 'c_front': ((214, 73, -14), (209, 128, 130), 76, EVE, 1.8), 'c_above': ((520, 330, -30), (205, 100, 215), 47, EVE, 1.8), 'c_back': ((-60, 210, 540), (200, 130, 270), 50, EVE, 1.8), 'c_court': ((180, 74, 60), (218, 120, 170), 84, EVE, 1.9),
 'c_quad': ((192, 98, 238), (218, 132, 322), 86, EVE, 1.9), 'c_library': ((210.5, 101, 306), (210.5, 124, 335), 96, IN, 2.4), 'c_libtop': ((222, 146, 308), (203, 106, 336), 94, IN, 2.4), 'c_hall': ((253, 99.5, 238), (253, 107, 290), 78, IN, 2.6), 'c_tree': ((349, 100, 220), (372, 116, 238), 98, EVE, 2.6), 'c_arena': ((334, 98, 55), (352, 68, 104), 88, EVE, 2.1), 'c_archive': ((168, 104, 350), (212, 170, 402), 82, EVE, 1.9), 'c_street': ((66, 99, 164), (58, 112, 250), 80, EVE, 1.9), 'c_chapel': ((97, 76, 68), (97, 84, 116), 80, IN, 2.6),
 'whole': ((-128, 132, -92), (92, 158, 205), 50, DAY, 1.0), 'front': ((97, 104, -70), (96, 160, 200), 60, DUSK, 1.05), 'bridge': ((99, 89, 33), (95, 140, 170), 74, DUSK, 1.1), 'court': ((86, 88.5, 107), (100, 146, 185), 84, DAY, 1.05), 'aerial': ((330, 262, -30), (96, 146, 206), 46, DAY, 1.0), 'back': ((335, 215, 420), (92, 160, 220), 50, REAR, 1.05),
 'nave': ((95, 108.5, 176), (97, 124, 232), 76, IN, 1.9), 'hall': ((96.5, 111, 238), (96.5, 119, 276), 88, IN, 1.9), 'halltop': ((112, 107, 246), (90, 146, 266), 90, IN, 1.9), 'west': ((52, 112, 128), (104, 152, 185), 66, DAY, 1.0)}
def draw(lib, W_, name, light=None, size=(1280, 800), spp=6, ao=3):
    names, g, T, inf, bx, lt = W_; c, l, a, e, ex = VIEWS[name]; e = light or e; env = np.array([*e[0], *e[1], *e[2], *e[3], *e[4], e[5]], np.float32); cam = np.array([*c, *l, a], np.float32); w, h = size; out = np.zeros((h, w, 3), np.float32); P = lambda v: v.ctypes.data_as(ctypes.c_void_p)
    lib.render(P(g), *g.shape, P(T), P(inf), P(bx), P(lt), P(cam), P(env), w, h, spp, ao, P(out)); o = out * ex * .92; o = np.clip((o * (2.51 * o + .03)) / (o * (2.43 * o + .59) + .14), 0, 1) ** (1 / 2.2); return Image.fromarray((o * 255 + .5).astype(np.uint8))
if __name__ == '__main__':
    npz, tex, so, out = sys.argv[1:5]; lib = ctypes.CDLL(so); names, g, T, inf, bx = load(npz, tex); g = cut(g, os.environ.get('CUT')); g = np.ascontiguousarray(g); T = np.ascontiguousarray(T); lt = np.zeros(g.shape, np.float32); P = lambda v: v.ctypes.data_as(ctypes.c_void_p); lib.lampgrid(P(g), *g.shape, P(inf), P(lt)); os.makedirs(out, exist_ok=True)
    E = os.environ.get
    for n in sys.argv[5:] or VIEWS: draw(lib, (names, g, T, inf, bx, lt), n, None, (int(E('W', 1280)), int(E('H', 800))), int(E('SPP', 6)), int(E('AO', 3))).save(f'{out}/{n}.png'); print(n, flush=True)
