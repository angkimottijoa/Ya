"""python3 build.py <mesh dir of tools/extract.py> <out.blend>   Tokyo Midtown Nihonbashi from shape.py + PLATEAU neighbours"""
import bpy, sys, json, os, math, random
import numpy as np, mapbox_earcut as earcut
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import *
CTX, OUT = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(n, c, rough=.5, metal=0, coat=0, alpha=1):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Alpha'].default_value = alpha; m.diffuse_color = (*c, alpha); return m
M = dict(vision=mat('Glass vision', (.17, .25, .32), .06, .82), spandrel=mat('Glass spandrel', (.23, .29, .3), .14, .75),
         clear=mat('Glass podium', (.075, .1, .105), .06, .45), crown=mat('Glass crown corner', (.3, .38, .4), .08, .5, 0, .55),
         fin=mat('Fin', (.55, .57, .58), .35, .8), dark=mat('Dark louvre', (.012, .013, .016), .8), slit=mat('Slit', (.008, .009, .012), .3),
         rib=mat('White rib', (.62, .63, .65), .4, .3), slat=mat('Crown slat', (.36, .36, .37), .4, .6), roof=mat('Roof', (.3, .31, .32), .85),
         green=mat('Planting', (.05, .11, .03), .9), stone=mat('Stone', (.5, .46, .41), .7), core=mat('Core panel', (.045, .05, .06), .35, .5),
         brick=mat('Brick', (.33, .2, .125), .8), dbrick=mat('Dark brick', (.13, .06, .04), .8), copper=mat('Copper roof', (.22, .5, .43), .6), white=mat('White panel', (.62, .63, .63), .6), warm=mat('Lit ceiling', (.9, .55, .22), .6),
         deck=mat('Deck', (.36, .34, .3), .8), water=mat('Water', (.03, .06, .06), .08), street=mat('Asphalt', (.11, .11, .115), .9), ctx=mat('Context plain', (.4, .41, .42), .8))
wb = M['warm'].node_tree.nodes['Principled BSDF']; wb.inputs['Emission Color'].default_value = (1, .6, .25, 1); wb.inputs['Emission Strength'].default_value = .6
KEY = list(M); cols = {}
def coll(n):
    if n not in cols: cols[n] = bpy.data.collections.new(n); sc.collection.children.link(cols[n])
    return cols[n]
class Mesh:
    def __init__(s): s.v, s.f, s.m = [], [], []
    def quad(s, a, b, c, d, m): i = len(s.v); s.v += [a, b, c, d]; s.f.append((i, i+1, i+2, i+3)); s.m.append(KEY.index(m))
    def box(s, a, b, n, w, t0, t1, z0, z1, m):
        """upright bar around a: b = direction along the wall, n = outward"""
        a, b, n = map(np.array, (a, b, n)); q = [a-b*w/2+n*t0, a+b*w/2+n*t0, a+b*w/2+n*t1, a-b*w/2+n*t1]; s.prism([tuple(p) for p in q], z0, z1, m, m)
    def prism(s, poly, z0, z1, wall, top=None):
        poly = ccw(poly); f = z1 if callable(z1) else (lambda x, y: z1)
        for (x, y), (X, Y) in zip(poly, poly[1:]+poly[:1]): s.quad((x, y, z0), (X, Y, z0), (X, Y, f(X, Y)), (x, y, f(x, y)), wall)
        if top: s.cap(poly, f, top); s.cap(poly, lambda x, y: z0, top, True)
    def cap(s, poly, f, m, flip=False):
        poly = ccw(poly)
        if not callable(f): z = f; f = lambda x, y: z
        i = len(s.v); s.v += [(x, y, float(f(x, y))) for x, y in poly]
        for t in earcut.triangulate_float64(np.array(poly), np.array([len(poly)], np.uint32)).reshape(-1, 3): t = t[::-1] if flip else t; s.f.append(tuple(i+int(k) for k in t)); s.m.append(KEY.index(m))
    def done(s, name, c='Tokyo Midtown Nihonbashi'):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); [me.materials.append(M[k]) for k in KEY]; me.polygons.foreach_set('material_index', s.m); me.update()
        o = bpy.data.objects.new(name, me); coll(c).objects.link(o); return o
def panels(poly, sp, closed=True):
    """walk an outline in straight panels of about sp metres, sharp corners kept -> [(p, q, outward)]"""
    p = [np.array(q, float) for q in ccw(poly)]; m = len(p); p = [p[i] for i in range(m) if np.hypot(*(p[i]-p[i-1])) > 1e-3]; m = len(p)
    ang = [abs((np.arctan2(*(p[(i+1) % m]-p[i])[::-1])-np.arctan2(*(p[i]-p[i-1])[::-1])+np.pi) % (2*np.pi)-np.pi) for i in range(m)]
    cor = [i for i in range(m) if ang[i] > .6] or [0]; out = []
    for a, b in zip(cor, cor[1:]+[cor[0]+m]):
        run = np.array([p[i % m] for i in range(a, b+1)]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(run, axis=0).T))]; n = max(1, round(L[-1]/sp))
        q = np.stack([np.interp(np.linspace(0, L[-1], n+1), L, run[:, k]) for k in (0, 1)], 1)
        for u, v in zip(q, q[1:]): d = (v-u)/np.hypot(*(v-u)); out.append((u, v, np.array((d[1], -d[0]))))
    return out
def inside(poly, x, y):
    c = False
    for (a, b), (e, f) in zip(poly, poly[1:]+poly[:1]):
        if (b > y) != (f > y) and x < (e-a)*(y-b)/(f-b)+a: c = not c
    return c
def in_slit(c): x, y = c; return (x > W-R-SL-.1 and x < W-R+.1 and y > N-SL-.1) or (x > W-SL-.1 and S+R-.1 < y < S+R+SL+.1) or (x < SL+.1 and N-R-SL-.1 < y < N-R+.1)
def facade(o, poly, z0, z1, dark=None, floor=4.5, sp=3.0, hide=(), fin=(.1, .2), mats=('vision', 'spandrel')):
    n = max(1, round((z1-z0)/floor)); h = (z1-z0)/n
    for u, v, w in panels(poly, sp):
        c = (u+v)/2; t = c+w*.4
        if any(inside(q, *t) for q in hide) or (hide and abs(c[0]) < .3 and w[0] < -.9 and c[1] > 1): continue
        if in_slit(c) and z0 > 12 and poly in (TOWER, TIER2, TIER3): o.quad((*u, z0), (*v, z0), (*v, z1), (*u, z1), 'slit'); continue
        for k in range(n):
            a = z0+k*h
            for b, e, m in ((a, a+h*.55, mats[0]), (a+h*.55, a+h, mats[1])):
                if dark and dark(*c, (b+e)/2, w): m = 'dark'
                o.quad((*u, b), (*v, b), (*v, e), (*u, e), m)
                if mats[0] != 'clear': p, q = u+w*.05, v+w*.05; o.quad((*p, e-.1), (*q, e-.1), (*q, e), (*p, e), 'fin')
        d = (v-u)/np.hypot(*(v-u)); o.box(u, d, w, fin[0], 0, fin[1], z0, z1, 'fin')
# ---- tower
def dk(x, y, z, n):
    if n[1] > .9: return (112 < z < 116.5 and 20 < x < 52) or (31 < z < 33.3 and 10 < x < 66) or (48 < z < 54 and min(abs(x-q) for q in (60, 45, 39, 34, 29, 14)) < 1.5) or (205 < z < 208 and min(abs(x-q) for q in (48, 34, 20)) < 3)
    if n[0] > .9: return (112 < z < 116.5 and abs(y-46) > 4) or (31 < z < 33.3 and y > 18) or (47 < z < 54 and (y < 27 or 58 < y < 73)) or (38 < z < 45 and int(y/3) % 5 == 1 and z % 4.5 < 2.2)
    if n[0] < -.8: return 107 < z < 111 and 36 < y < 48
    return False
o = Mesh(); facade(o, TOWER, Z_LOBBY, Z_T1, dk, hide=[WING] and []); o.cap(TOWER, Z_T1, 'roof')
facade(o, TIER2, Z_T1, Z_T2, lambda x, y, z, n: n[0] < -.5 and z > Z_T2-2.2, floor=4.3); o.cap(TIER2, Z_T2, 'roof')
facade(o, TIER3, Z_T2, Z_LOUVRE, None, floor=4.17); o.cap(TIER3, Z_LOUVRE, 'roof')
def line(o, poly, z, h, keep, m='dark', out=.05):
    for u, v, w in panels(poly, 3.0):
        c = (u+v)/2
        if keep(*c, w) and not in_slit(c): o.quad((*(u+w*out), z), (*(v+w*out), z), (*(v+w*out), z+h), (*(u+w*out), z+h), m)
for z in (239.6, 242.0): line(o, TIER2, z, .8, lambda x, y, n: n[0] < -.5)
line(o, TOWER, 199.4, .8, lambda x, y, n: n[0] < -.5 and y < 50)
for z in (245.3, 248.0, 250.7, 253.4): line(o, TIER3, z, .9, lambda x, y, n: (n[1] > .95 and x < W-R-4) or (n[0] > .95 and y > S+R+4))
o.done('Tower')
# ---- crown: slats in front of a dark inner screen, glass on the round corners
o = Mesh(); inner = [(x-2*a/max(np.hypot(a, b), 1), y-2*b/max(np.hypot(a, b), 1)) for (x, y) in TIER3 for a, b in [(x-45, y-47)]]
o.prism(inner, Z_LOUVRE, lambda x, y: float(crown(x, y))-1.2, 'dark')
for u, v, w in panels(TIER3, 1.0):
    c = (u+v)/2
    if in_slit(c): o.quad((*u, Z_LOUVRE), (*v, Z_LOUVRE), (*v, crown(*v)), (*u, crown(*u)), 'slit'); continue
    corner = (abs(w[0]) > .12 and abs(w[1]) > .12) and (c[1] > N-R or (c[0] > W-R and c[1] < S+R))
    if corner:
        o.quad((*u, Z_LOUVRE), (*v, Z_LOUVRE), (*v, crown(*v)), (*u, crown(*u)), 'crown'); d = (v-u)/np.hypot(*(v-u)); o.box(u, d, w, .1, 0, .15, Z_LOUVRE, float(crown(*u)), 'fin')
    else:
        d = (v-u)/np.hypot(*(v-u)); o.box(c, d, w, .55, -.5, .12, Z_LOUVRE, float(crown(*c)), 'slat')
o.prism(PENT, Z_LOUVRE, 268, 'slat', 'roof'); o.done('Crown')
# ---- wing
o = Mesh(); dw = lambda x, y, z, n: n[0] < -.9 and ((52 < z < 60 and 4 < y < 22) or (60 < z < 64 and 12 < y < 19))
south = lambda c, w: w[1] < -.9 and c[1] < 1
keep = [TOWER]
def wing(o, poly, z0, z1, **k):
    q = Mesh(); facade(q, poly, z0, z1, hide=keep, **k); o_ = len(o.v)
    for f, m in zip(q.f, q.m):
        ys = [q.v[i][1] for i in f]; xs = [q.v[i][0] for i in f]
        if max(ys) < .35: continue                 # the south wall is panelled, see below
        o.v += [q.v[i] for i in f]; k_ = len(o.v); o.f.append(tuple(range(k_-len(f), k_))); o.m.append(m)
wing(o, WING, Z_MID, Z_WING, dark=dw); o.cap(WING, Z_WING, 'roof')
wing(o, MID, Z_MID0, Z_MID, floor=7.25, sp=2.6, fin=(.16, .3), mats=('vision', 'vision')); o.cap(MID, Z_MID, 'roof')
x0 = (478-868)/PX
o.quad((x0, 0, Z_MID0), (0, 0, Z_MID0), (0, 0, Z_WING), (x0, 0, Z_WING), 'core')
for i, x in enumerate(np.arange(x0+.4, 58.5, .8)):
    if (x-x0) % 30 < 22: o.box((x, 0), (1, 0), (0, -1), .3, 0, .25, Z_POD if x < 0 else 20, Z_WING, 'rib')
for a, b in ((505, 535), (675, 765), (832, 900)): o.prism(P((a, 1155), (b, 1155), (b, 1210), (a, 1210)), Z_WING, 111, 'slat', 'roof')
o.prism(P((505, 1090), (860, 1090), (860, 1100), (505, 1100)), Z_WING, 109, 'rib', 'rib')
o.prism(P((560, 1005), (770, 1005), (770, 1030), (560, 1030)), Z_WING, 107.2, 'green', 'green'); o.done('Wing')
o = Mesh(); o.prism(CORE, 13, 109, 'core', 'roof'); o.prism(CORE2, 13, 39, 'dark', 'roof')
for x in np.arange(59, 74, .5): o.box((x, 0), (1, 0), (0, -1), .08, 0, .15, 13, 39, 'fin')
for y in np.arange(.3, 10, .5): o.box((74, y), (0, 1), (1, 0), .08, 0, .15, 13, 39, 'fin')
o.prism([(30, 0), (W, 0), (W, S+4), (30, S+4)], 0, 17, 'stone', 'roof')
for y in np.arange(.2, S+4, .4): o.box((W, y), (0, 1), (1, 0), .14, 0, .2, 5, 17, 'slat')
for x in np.arange(30.2, W, .4): o.box((x, 0), (1, 0), (0, -1), .14, 0, .2, 5, 17, 'slat')
for z in np.arange(17.5, 39, 4.3): o.box((66.35, 0), (1, 0), (0, -1), 15.3, 0, .2, z, z+.25, 'slat'); o.box((74, 5), (0, 1), (1, 0), 10.3, 0, .2, z, z+.25, 'slat')
o.done('South core')
# ---- podium
o = Mesh()
def shift(poly, d):
    p = np.array(ccw(poly)); a = p-np.roll(p, 1, 0); b = np.roll(p, -1, 0)-p; a /= np.hypot(*a.T)[:, None]+1e-9; b /= np.hypot(*b.T)[:, None]+1e-9
    n = np.stack([a[:, 1]+b[:, 1], -a[:, 0]-b[:, 0]], 1); n /= np.maximum((n**2).sum(1)[:, None]/2, .35)
    return [tuple(q) for q in p+n*d]
body = shift(PODIUM, -1.0); q = Mesh()
facade(o, shift(MID, -.8), Z_POD, Z_MID0, hide=keep, floor=7, sp=2.6, fin=(.08, .1), mats=('clear', 'clear')); o.cap(MID, Z_MID0, 'dark', True)
facade(o, body, 0, Z_POD, hide=keep, floor=5, sp=2.6, fin=(.1, .12), mats=('clear', 'clear')); o.cap(PODIUM, Z_POD-.3, 'deck')
for z0, z1, lim in BANDS:
    ring = shift(PODIUM, .9)
    for u, v, w in panels(ring, .55):
        c = (u+v)/2
        if (lim is not None and c[0] > lim) or inside(TOWER, *(c+w)) or c[0] > 29 or (w[1] < -.9 and c[1] < 0): continue
        d = (v-u)/np.hypot(*(v-u)); o.quad((*u, z0), (*v, z0), (*v, z1), (*u, z1), 'rib'); o.box(c, d, w, .28, 0, .22, z0, z1, 'rib')
    if lim is None:
        o.cap(ring, z1, 'deck'); o.cap(ring, z0, 'white', True)
for z in (15.5, 9.9): line(o, body, z, .15, lambda x, y, n: y > 3 and not inside(TOWER, x, y+.5) and int(x/2.6) % 2, 'warm', .06)
o.prism(P((385, 1092), (470, 1092), (470, 1165), (385, 1165)), Z_POD, 31.5, 'green', 'green')
o.quad(*[(*(np.array(p)), z) for p, z in ((P((370, 1130))[0], 1.5), (P((370, 1072))[0], 1.5), (P((370, 1072))[0], 10), (P((370, 1130))[0], 10))][::-1], 'slat'); o.done('Podium')
# ---- foot of the tower, deck, bridges
o = Mesh(); low = shift([p for p in TOWER if not in_slit(np.array(p))], -3.5); facade(o, low, 0, Z_LOBBY, floor=6.5, sp=3, fin=(.1, .1), mats=('clear', 'clear')); o.cap(TOWER, Z_LOBBY, 'dark', True)
for u, v, w in panels([p for p in TOWER if not in_slit(np.array(p))], 9): o.prism([tuple(u-w*1.5+np.array(k)*.7) for k in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0, Z_LOBBY, 'stone')
o.prism(DECK, 7.2, Z_DECK, 'dark', 'deck'); o.prism(LINK, 9, 13.5, 'clear', 'roof')
for u, v, w in panels(DECK, .6):
    c = (u+v)/2
    if not inside(TOWER, *(c+w)): o.box(c, (v-u)/np.hypot(*(v-u)), w, .3, 0, .2, 7.2, 9.6, 'rib')
o.done('Deck and foot')
# ---- blocks B and A
def frame(q): a, b, c, d = map(np.array, q); return a, b, c, d
o = Mesh(); o.prism(shift(BLOCK_B, -2.6), 0, 27.5, 'dark', 'dark'); bb = ccw(BLOCK_B)
for u, v in zip(bb, bb[1:]+bb[:1]):
    u, v = np.array(u), np.array(v); L = np.hypot(*(v-u)); d = (v-u)/L; w = np.array((d[1], -d[0])); long = L > 25; n = max(2, round(L/5)); wd = L/n
    for z0, z1, m in ((5.5, 7.2, 'brick'), (12, 14.5, 'brick'), (26.6, 28, 'brick'), (28, 31, 'white')): o.box((u+v)/2, d, w, L, -2.7, .15, z0, z1, m)
    for i in range(n+1): o.box(u+d*wd*i, d, w, 1.3 if long else 1.6, -2.7, .1, 0, 5.5, 'stone'); o.box(u+d*wd*i, d, w, .9, -2.7, .1, 5.5, 26.6, 'brick')
    if long:
        for z in (17.6, 20.7, 23.8): o.box((u+v)/2, d, w, L, -2.7, 0, z-.45, z, 'brick'); 
        for z in (14.5, 17.6, 20.7, 23.8): o.box((u+v)/2, d, w, L, -.12, -.06, z, z+1.1, 'slit')
        o.box((u+v)/2, d, w, L, -.9, -.8, 7.2, 12, 'clear')
    else: o.box((u+v)/2, d, w, L, -.6, 0, 14.5, 26.6, 'brick'); o.box((u+v)/2, d, w, L*.8, -.9, -.8, 7.2, 12, 'clear')
d = np.array(BLOCK_B[0])-np.array(BLOCK_B[3]); L = np.hypot(*d); d /= L; e = np.array((-d[1], d[0]))
if (np.array(BLOCK_B[1])-np.array(BLOCK_B[0]))@e < 0: e = -e
a, c = np.array(BLOCK_B[3])-d*.25-e*.25, np.array(BLOCK_B[0])+d*.25-e*.25; q = [tuple(p) for p in (a, c, c+e*11, a+e*11)]; o.prism(q, 6, 28.5, 'clear', 'roof')     # west end: white uprights over glass
for u, v, w in panels(q, 1.1): o.box(u, (v-u)/np.hypot(*(v-u)), w, .35, 0, .5, 6, 28.5, 'white')
o.prism(BLOCK_B, 28.2, 30.9, 'white', 'roof'); o.done('Block B', 'Riverside blocks')
o = Mesh(); o.prism(BLOCK_A2, 0, 30, 'white', 'roof'); o.prism(BLOCK_A, 0, 24.5, 'dbrick', 'white'); o.prism(shift(BLOCK_A, -.9), 24.5, 28.5, 'white', 'copper')
o.prism(shift(BLOCK_A, .25), 0, 6.2, 'white', 'white'); o.prism(shift(BLOCK_A, .35), 24.2, 24.8, 'white', 'white'); o.prism(shift(BLOCK_A, .2), 20.6, 21, 'white', 'white')
for u, v, w in panels(BLOCK_A, 2.5):
    c = (u+v)/2; d = (v-u)/np.hypot(*(v-u))
    if inside(BLOCK_A2, *(c+w)): continue
    for z, h in ((1, 4.2), (7.3, 1.9), (10.9, 1.9), (14.2, 1.9), (17.5, 1.9), (21.7, 1.8)): o.box(c, d, w, 1.1, 0, .3 if z < 2 else .06, z, z+h, 'slit')
    o.box(c-w*.9, d, w, 1.1, 0, .06, 25.6, 27.4, 'slit')
o.done('Block A, old Nomura building', 'Riverside blocks')
# ---- PLATEAU neighbours, turned into the plan frame with the four corners of COREDO
src = np.array([(-110, -64.9), (-11.8, -114.2), (6.9, -77.3), (-91.2, -28.)]); dst = np.array(P((372, 1578), (1058, 1578), (1058, 1325), (372, 1325)))
a = (src-src.mean(0))@(1, 1j); b = (dst-dst.mean(0))@(1, 1j); r = np.vdot(a, b); r /= abs(r); print('turn', round(math.degrees(np.angle(r)), 2), 'residual m', np.abs(a*r-b).round(2))
def turn(x, y): z = (x-src[:, 0].mean()+1j*(y-src[:, 1].mean()))*r; return z.real+dst[:, 0].mean(), z.imag+dst[:, 1].mean()
def tex(p):
    n = os.path.basename(p)
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(p); t.links.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .5; return m
def tri(rings):
    p = np.array([q for g in rings for q in g['pts']]); e = np.array(rings[0]['pts']); f = np.roll(e, -1, 0); n = np.array([((e[:, 1]-f[:, 1])*(e[:, 2]+f[:, 2])).sum(), ((e[:, 2]-f[:, 2])*(e[:, 0]+f[:, 0])).sum(), ((e[:, 0]-f[:, 0])*(e[:, 1]+f[:, 1])).sum()])
    n /= np.linalg.norm(n) or 1; u = np.cross(n, (0, 0, 1.)); u = np.array((1., 0, 0)) if np.linalg.norm(u) < 1e-6 else u/np.linalg.norm(u); v = np.cross(n, u)
    return earcut.triangulate_float64(np.stack([p@u, p@v], 1), np.cumsum([len(g['pts']) for g in rings]).astype(np.uint32)).reshape(-1, 3).tolist()
skip = 0
for g in json.load(open(CTX+'/mesh.json'))['buildings']:
    pts = [q for l in g['polys'] for k in l['rings'] for q in k['pts']]; zb = min(q[2] for q in pts); cx, cy = turn(*np.mean([(q[0], q[1]) for q in pts], 0))
    if inside(PODIUM, cx, cy) or inside(TOWER, cx, cy) or inside(BLOCK_B, cx, cy): skip += 1; print('replaced', g['id'], g['height']); continue
    v, f, uv, mi, ms = [], [], [], [], []
    for l in g['polys']:
        if l['kind'] == 'GroundSurface' or any(len(k['pts']) < 3 for k in l['rings']): continue
        t = l.get('tex'); m = tex(CTX+'/tex/'+t) if t and os.path.exists(CTX+'/tex/'+t) else M['ctx']
        if m not in ms: ms.append(m)
        i = len(v); al = [q for k in l['rings'] for q in k['pts']]; au = [q for k in l['rings'] for q in (k.get('uv') or [[0, 0]]*len(k['pts']))]; au = au if len(au) == len(al) else [[0, 0]]*len(al)
        v += [(*turn(q[0], q[1]), q[2]-zb) for q in al]
        for t in ([list(range(len(al)))] if len(l['rings']) == 1 else tri(l['rings'])): f.append([i+k for k in t]); uv += [au[k] for k in t]; mi.append(ms.index(m))
    me = bpy.data.meshes.new(g['id']); me.from_pydata(v, [], f); [me.materials.append(m) for m in ms]; me.polygons.foreach_set('material_index', mi); me.uv_layers.new().data.foreach_set('uv', np.array(uv, float).ravel()); me.update()
    ob = bpy.data.objects.new(g['name'] or g['id'], me); ob['plateau_id'] = g['id']; ob['height_m'] = g['height']; coll('PLATEAU neighbours').objects.link(ob)
o = Mesh(); o.quad((-900, -900, -.1), (900, -900, -.1), (900, 900, -.1), (-900, 900, -.1), 'street'); a, b = map(np.array, P((470, 625), (1245, 160))); d = (b-a)/np.hypot(*(b-a)); n = np.array((-d[1], d[0]))
o.quad(*[(*q, .05) for q in (a-d*150+n*2, b+d*150+n*2, b+d*150+n*42, a-d*150+n*42)], 'water'); o.done('Ground', 'Ground')
print('replaced', skip, 'faces', sum(len(o.data.polygons) for o in cols['Tokyo Midtown Nihonbashi'].objects))
w = bpy.data.worlds.new('Sky'); sc.world = w; w.use_nodes = True; t = w.node_tree; g = t.nodes['Background']   # bright broken cloud
no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 7; no.inputs['Distortion'].default_value = .4
tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 2.2); rp = t.nodes.new('ShaderNodeValToRGB')
rp.color_ramp.elements[0].position = .38; rp.color_ramp.elements[0].color = (.27, .36, .47, 1); rp.color_ramp.elements[1].position = .6; rp.color_ramp.elements[1].color = (.78, .82, .87, 1)
t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs['Vector']); t.links.new(no.outputs[0], rp.inputs[0]); t.links.new(rp.outputs[0], g.inputs[0]); g.inputs[1].default_value = 1.75
su = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); su.data.energy = 2.2; su.data.angle = .3; su.rotation_euler = (math.radians(52), 0, math.radians(-128)); coll('Ground').objects.link(su)
sc.render.engine = 'CYCLES'; sc.view_settings.view_transform = 'AgX'
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
