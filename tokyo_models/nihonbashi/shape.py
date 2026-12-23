"""Tokyo Midtown Nihonbashi (block C, 284 m): outlines and heights in metres, no Blender needed.
Frame: x along the south street, y away from it, origin = south end of the tower's west face, z = 0 street.
Outlines: read off the site plan in Mitsui Fudosan's release of 2021-12-07 (6.25 px/m, checked on the COREDO building in OSM).
Heights: 284 m and the storeys are published; the other levels were solved from photographs matched to the plan (+-2 m)."""
import numpy as np
PX = 6.25
def P(*q): return [((x-868)/PX, (1222-y)/PX) for x, y in q]
W, S, N = 79.2, 8.3, 86.2                          # tower: east face, south face, north face
Z_DECK, Z_LOBBY = 8.4, 13.0
Z_POD, Z_MID0, Z_MID, Z_WING = 30.0, 37.0, 51.5, 106.0
Z_T1, Z_T2, Z_LOUVRE = 201.0, 244.0, 256.5         # roofs of the two setbacks, foot of the crown
def crown(x, y): return 284 - 10*np.clip(x, 0, W)/W - 7*(N-np.clip(y, S, N))/(N-S)
BANDS = [(26.5, 30.0, None), (22.8, 25.1, -57.0), (16.0, 19.6, None), (10.4, 14.2, None)]   # white ribbed bands; third value: only west of this x

def fillet(pts, rad, n=10):
    """closed polygon with rounded corners"""
    out = []; m = len(pts)
    for i in range(m):
        a, b, c = (np.array(pts[j % m], float) for j in (i-1, i, i+1)); r = rad[i]
        u, v = a-b, c-b; lu, lv = np.hypot(*u), np.hypot(*v); u /= lu; v /= lv
        th = np.arccos(np.clip(u@v, -1, 1))
        if r <= 0 or th > 3.1: out.append(tuple(b)); continue
        t = min(r/np.tan(th/2), lu*.98, lv*.98); r = t*np.tan(th/2)
        o = b+(u+v)/np.hypot(*(u+v))*r/np.sin(th/2); p, q = b+u*t-o, b+v*t-o
        a0 = np.arctan2(p[1], p[0]); da = (np.arctan2(q[1], q[0])-a0+np.pi) % (2*np.pi)-np.pi
        out += [tuple(o+r*np.array((np.cos(a0+da*k/n), np.sin(a0+da*k/n)))) for k in range(n+1)]
    return out
def spline(pts, n=8):
    p = np.array([pts[0]]+list(pts)+[pts[-1]], float); o = []
    for i in range(1, len(p)-2):
        for t in np.arange(n)/n:
            o.append(tuple(.5*(2*p[i]+(p[i+1]-p[i-1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t*t+(3*p[i]-p[i-1]-3*p[i+1]+p[i+2])*t**3)))
    return o+[tuple(p[-1])]
R = 7.0                                            # rounded corners; the dark slit follows each on one side
SL = 1.3                                           # slit width and depth
def ccw(p): a = np.array(p); return list(p) if np.sum(a[:, 0]*np.roll(a[:, 1], -1)-np.roll(a[:, 0], -1)*a[:, 1]) > 0 else list(p)[::-1]
def tower(west=None):
    """counter clockwise from the south west corner; west = curve of a setback, north to south"""
    if west is None: head = fillet([(0, N), (0, S), (W, S), (W, N)], [0, 9, R, R])[1:]
    else:
        w = spline(west); k = len(w); head = fillet(w+[(W, S), (W, N)], [0]*(k-1)+[5, R, R])
    i = min(range(len(head)), key=lambda i: abs(head[i][0]-W)+abs(head[i][1]-(S+R)))
    head = head[:i+1]+[(W-SL, S+R+.01), (W-SL, S+R+SL), (W, S+R+SL)]+head[i+1:]
    j = min(range(len(head)), key=lambda i: abs(head[i][1]-N)+abs(head[i][0]-(W-R)))
    head = head[:j+1]+[(W-R-.01, N-SL), (W-R-SL, N-SL), (W-R-SL, N)]
    nw = [(R+R*np.cos(a), N-R+R*np.sin(a)) for a in np.linspace(np.pi/2, np.pi, 11)]
    out = head+nw+[(SL, N-R-.01), (SL, N-R-SL)]
    if west is None: out += [(0, N-R-SL)]
    return out
T2W = [(0, N-R-SL)]+P( (885, 830), (910, 930), (935, 1030), (955, 1090), (975, 1140))+[(23.5, S)]
T3W = [(0, N-R-SL)]+P( (905, 800), (945, 890), (985, 980), (1020, 1060), (1050, 1120))+[(38.5, S)]
TOWER, TIER2, TIER3 = tower(), tower(T2W), tower(T3W)
IN = 30.0                                          # wing outlines run on into the tower
WING = fillet(P((868, 860), (868, 983), (478, 983), (478, 1222))+[(IN, 0), (IN, N-26)], [0, 12, 12.8, 0, 0, 0])
MID = fillet(P((868, 830), (868, 918), (475, 918), (475, 1222))+[(IN, 0), (IN, N-20)], [0, 9.6, 17, 0, 0, 0])
PODIUM = fillet(P((868, 830), (868, 918), (475, 918), (475, 1042), (372, 1042), (372, 1222))+[(IN, 0), (IN, N-20)], [0, 9.6, 14, 1.5, 5, 0, 0, 0])
CORE = [(0, 0), (58.7, 0), (58.7, S+4), (0, S+4)]  # dark service core on the south side
CORE2 = [(58.7, 0), (74, 0), (74, S+2), (58.7, S+2)]
PENT = P((1048, 850), (1190, 850), (1190, 998), (1048, 998))
DECK = P((930, 700), (930, 683), (1128, 580), (1140, 560), (1072, 452), (1108, 438), (1165, 545), (1210, 600), (1345, 600), (1363, 615), (1363, 700))
LINK = P((718, 1218), (772, 1218), (772, 1330), (718, 1330))      # footbridge to COREDO
BLOCK_B = P((948, 398), (1215, 220), (1285, 300), (1004, 480))
BLOCK_A = P((722, 464), (454, 619), (510, 724), (785, 577))         # the old Nomura building, kept (outline: OSM)
BLOCK_A2 = P((788, 426), (722, 464), (785, 577), (846, 543))        # its new white east end
